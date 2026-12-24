"""Composition edge of the cover-photo prompt ideas ("Mais ideias").

Builds the ideas service over the container's fast LLM service (the
``LLM_MODEL_QUEUE_FAST`` queue when configured) with the ideas' token cap and
temperature bound on its chat model, and injects the versioned prompts (one per
concurrent call) and their Langfuse trace from the agents layer.
``api/dependencies`` is the sanctioned container-locator seam.
"""

from __future__ import annotations

from rag_backend.agents.cover_prompt_prompts import (
    CoverIdeasCompletion,
    cover_ideas_prompts,
    cover_ideas_trace,
)
from rag_backend.api.dependencies.knowledge import get_container
from rag_backend.application.services.carousel.cover_prompt_ideas_service import (
    CoverIdeasPorts,
    CoverPromptIdeasService,
)


def get_cover_prompt_ideas_service() -> CoverPromptIdeasService:
    """The cover-photo idea generator on the fast LLM queue."""
    first, *others = cover_ideas_prompts()
    chat_model = get_container().fast_llm_service().chat_model
    return CoverPromptIdeasService(
        CoverIdeasPorts(
            llm=CoverIdeasCompletion(chat_model),
            render_prompt=first,
            more_prompts=tuple(others),
            trace=cover_ideas_trace,
        )
    )


__all__ = ["get_cover_prompt_ideas_service"]
