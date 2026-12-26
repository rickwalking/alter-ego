"""The writer on a chat model: one versioned prompt, traced, with a time for each model.

What the person asked and every text of the slide go in as delimited data.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from contextlib import AbstractContextManager
from dataclasses import dataclass

import structlog
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage

from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.agents.prompts.delimiting import delimited
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.agents.prompts.team_notes import with_note
from rag_backend.application.services.carousel.draft_blob_text import (
    parse_object_text,
)
from rag_backend.domain.constants.langfuse_tracing import (
    TRACE_CONTENT_TYPE_CAROUSEL,
    TRACE_FIELD_AGENT_NAME,
    TRACE_FIELD_CONTENT_TYPE,
    TRACE_FIELD_PHASE,
    TRACE_FIELD_PROJECT_ID,
    TRACE_FIELD_USER_ID,
)
from rag_backend.modules.slide_editor.application.reword import (
    RewordRequest,
    WriterTask,
    WriterUnavailableError,
)
from rag_backend.modules.slide_editor.constants import REWORD_MODEL_SECONDS, Wish

logger = structlog.get_logger(__name__)

_DOMAIN, _NAME, _VERSION = "slide_reword", "reword", "v1"
_TRACE_PHASE = "slide_reword"
_TRACE_AGENT = "slide_writer"
_LOG_MODEL_FAILED = "slide_reword_model_failed"
_ANSWER = "words"
_LANGUAGES = {"pt": "Brazilian Portuguese", "en": "English"}
_WISHES = {
    Wish.SHORTER: "Fewer words, same meaning. The new words must be shorter.",
    Wish.SIMPLER: "Everyday words somebody without training in the subject knows.",
    Wish.MORE_DIRECT: "Say it straight: the point first, no detours or hedging.",
}


@dataclass(frozen=True)
class WriterBrief:
    """For whom the writer works: the studio's voice, its note and the trace."""

    project_id: str
    user_id: str
    voice: str = ""
    note: str = ""

    def trace(self) -> AbstractContextManager[object]:
        """The Langfuse trace of one request."""
        from rag_backend.infrastructure.monitoring_langfuse import (
            propagate_attributes,
        )

        return propagate_attributes(
            metadata={
                TRACE_FIELD_PROJECT_ID: self.project_id,
                TRACE_FIELD_PHASE: _TRACE_PHASE,
                TRACE_FIELD_AGENT_NAME: _TRACE_AGENT,
                TRACE_FIELD_USER_ID: self.user_id,
                TRACE_FIELD_CONTENT_TYPE: TRACE_CONTENT_TYPE_CAROUSEL,
            }
        )


def _data(value: str, tag: str) -> str:
    return delimited(sanitize_llm_input(value), tag)


def _wanted(request: RewordRequest) -> str:
    return _data(_WISHES.get(request.wish, request.feedback), "request")


def reword_prompt(
    task: WriterTask, brief: WriterBrief
) -> tuple[str, dict[str, object]]:
    """The prompt of one try, with its model settings."""
    others = "\n".join(task.slide.values())
    prompt, settings = render_prompt(
        _DOMAIN,
        _NAME,
        {
            "whole_text": _data(task.whole_text, "whole_text"),
            "slide": _data(others, "slide"),
            "words": _data(task.words, "words"),
            "request": _wanted(task.request),
            "voice": brief.voice and delimited(brief.voice, "voice"),
            "problems": task.problems and _data("\n".join(task.problems), "problems"),
            "language": _LANGUAGES[task.request.language],
            "max_characters": task.max_characters,
            "has_bold": task.has_bold,
        },
        version=_VERSION,
    )
    return with_note(brief.note, prompt), settings


def _new_words(answer: str) -> str:
    """The words of the answer; empty when it is not the object that was asked."""
    words = (parse_object_text(answer) or {}).get(_ANSWER)
    return words if isinstance(words, str) else ""


@dataclass(frozen=True)
class ModelWriter:
    """``Writer`` on the fast model, and on its fallback when that one fails."""

    model: BaseChatModel
    brief: WriterBrief

    async def write(self, task: WriterTask) -> str:
        """The new words of the first model that answers."""
        prompt, settings = reword_prompt(task, self.brief)
        with self.brief.trace():
            for model in self._models():
                answer = await _answer(model, prompt, settings)
                if answer:
                    return _new_words(answer)
        raise WriterUnavailableError

    def _models(self) -> Iterator[BaseChatModel]:
        from rag_backend.infrastructure.external.routed_chat_model import HasFallback

        yield self.model
        other = (
            self.model.as_fallback() if isinstance(self.model, HasFallback) else None
        )
        if other is not None:
            yield other


async def _answer(
    model: BaseChatModel, prompt: str, settings: dict[str, object]
) -> str:
    """What the model says in its time; empty when it fails."""
    from rag_backend.infrastructure.monitoring_langfuse import (
        get_langfuse_runnable_config,
    )

    call = model.bind(**settings).ainvoke(
        [HumanMessage(content=prompt)], get_langfuse_runnable_config()
    )
    try:
        message = await asyncio.wait_for(call, REWORD_MODEL_SECONDS)
    except Exception as exc:
        logger.warning(_LOG_MODEL_FAILED, error=type(exc).__name__)
        return ""
    return str(message.content).strip()


__all__ = ["ModelWriter", "WriterBrief", "reword_prompt"]
