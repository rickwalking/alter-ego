"""Composition edge of the writer who finds other words for a slide.

Everything the writer needs of the database is read here, before a model is asked.
"""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.agents.persona_agent import PersonaAgent
from rag_backend.api.dependencies.knowledge import get_container
from rag_backend.application.services.carousel.content_mode_brief import (
    load_content_mode_brief,
    prompts_of,
)
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_LEGACY
from rag_backend.domain.models.prompt_scope import PromptScope
from rag_backend.modules.editorial.public import PovInputsAcl
from rag_backend.modules.slide_editor.public import ModelWriter, Writer, WriterBrief


def get_reword_model() -> BaseChatModel:
    """The fast role, with its fallback."""
    return get_container().fast_llm_service().chat_model


async def _style_guide(db: AsyncSession, project_id: str, scope: PromptScope) -> str:
    """How the carousel's texts are written; empty when nothing says it."""
    persona = await PovInputsAcl(db).project_persona(project_id)
    if persona is not None:
        return PersonaAgent(persona, get_reword_model(), scope).style_guide()
    if scope.pack == PROMPT_PACK_LEGACY:
        return ""
    return PersonaAgent.company_style_guide(scope, None)


async def slide_writer(db: AsyncSession, project_id: str, user_id: str) -> Writer:
    """The writer of the carousel's own studio."""
    scope = prompts_of(await load_content_mode_brief(db, project_id))
    brief = WriterBrief(
        project_id=project_id,
        user_id=user_id,
        voice=await _style_guide(db, project_id, scope),
        note=scope.notes.writing,
    )
    return ModelWriter(get_reword_model(), brief)


__all__ = ["get_reword_model", "slide_writer"]
