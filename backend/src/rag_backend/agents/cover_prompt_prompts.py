"""Versioned cover-photo idea prompts (``agents/prompts/cover_prompt/``), trace and model.

The API composition edge injects these into the ideas service, so the application
layer imports neither the prompt registry, the Langfuse adapter nor LangChain.
:class:`CoverIdeasCompletion` binds the ideas' token cap and temperature on the fast
chat model itself. The topic and the palette line are sanitised (angle brackets
and injection phrases stripped), so neither can close the template's data markers.

"Mais ideias" uses ``ideas`` v6, one prompt per concurrent call, each for its own
kind of photo. An automatic cover's scene uses ``ideas`` v5, which asks for fewer ideas and lists
the clothes, poses and places of the latest covers, and its own trace phase.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage

from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.domain.constants.cover_prompt_ideas import (
    IDEA_CALLS,
    IDEA_MAX_LEN,
    IDEAS_MAX_TOKENS,
    IDEAS_PER_CALL,
    IDEAS_TEMPERATURE,
    LANGUAGE_BY_LOCALE,
    PROMPT_COVER_PROMPT_IDEAS,
    PROMPT_COVER_PROMPT_IDEAS_VERSION,
    PROMPT_DOMAIN_COVER_PROMPT,
    TRACE_AGENT_COVER_PROMPT_IDEAS,
    TRACE_CONTENT_TYPE_CAROUSEL,
    TRACE_PHASE_COVER_PROMPT_IDEAS,
    IdeaLocale,
)
from rag_backend.domain.constants.cover_scene import (
    PROMPT_COVER_SCENE_VERSION,
    SCENE_IDEA_COUNT,
    TRACE_AGENT_COVER_SCENE,
    TRACE_PHASE_COVER_SCENE,
)
from rag_backend.domain.constants.langfuse_tracing import (
    TRACE_FIELD_AGENT_NAME,
    TRACE_FIELD_CONTENT_TYPE,
    TRACE_FIELD_PHASE,
    TRACE_FIELD_PROJECT_ID,
    TRACE_FIELD_USER_ID,
)
from rag_backend.domain.models.cover_scene import CoverScene
from rag_backend.infrastructure.monitoring_langfuse import (
    get_langfuse_runnable_config,
    propagate_attributes,
)

IdeasRenderer = Callable[[str, str, IdeaLocale], str]


def _ideas_variables(topic: str, palette: str, locale: IdeaLocale) -> dict[str, object]:
    return {
        "topic": sanitize_llm_input(topic),
        "palette": sanitize_llm_input(palette),
        "language": LANGUAGE_BY_LOCALE[locale],
        "count": IDEAS_PER_CALL,
        "max_len": IDEA_MAX_LEN,
    }


def cover_ideas_prompt(call: int) -> IdeasRenderer:
    """The ideas prompt of concurrent call number ``call`` (from 1)."""

    def _render(topic: str, palette: str, locale: IdeaLocale) -> str:
        prompt, _ = render_prompt(
            PROMPT_DOMAIN_COVER_PROMPT,
            PROMPT_COVER_PROMPT_IDEAS,
            {**_ideas_variables(topic, palette, locale), "call": call},
            version=PROMPT_COVER_PROMPT_IDEAS_VERSION,
        )
        return prompt

    return _render


def cover_ideas_prompts() -> tuple[IdeasRenderer, ...]:
    """The ideas prompts of every concurrent call, in order."""
    return tuple(cover_ideas_prompt(call) for call in range(1, IDEA_CALLS + 1))


def cover_scene_prompt(
    latest: tuple[CoverScene, ...],
) -> IdeasRenderer:
    """The ideas prompt of an automatic cover, away from the ``latest`` scenes."""
    used = [
        {
            "wardrobe": sanitize_llm_input(scene.wardrobe),
            "pose": sanitize_llm_input(scene.pose),
            "location": sanitize_llm_input(scene.location),
        }
        for scene in latest
    ]

    def _render(topic: str, palette: str, locale: IdeaLocale) -> str:
        prompt, _ = render_prompt(
            PROMPT_DOMAIN_COVER_PROMPT,
            PROMPT_COVER_PROMPT_IDEAS,
            {
                **_ideas_variables(topic, palette, locale),
                "count": SCENE_IDEA_COUNT,
                "latest": used,
            },
            version=PROMPT_COVER_SCENE_VERSION,
        )
        return prompt

    return _render


def cover_scene_trace(
    project_id: str,
) -> Callable[[str], AbstractContextManager[object]]:
    """The Langfuse phase trace of one scene call for the carousel."""

    def _trace(user_id: str) -> AbstractContextManager[object]:
        return propagate_attributes(
            metadata={
                TRACE_FIELD_PHASE: TRACE_PHASE_COVER_SCENE,
                TRACE_FIELD_AGENT_NAME: TRACE_AGENT_COVER_SCENE,
                TRACE_FIELD_USER_ID: user_id,
                TRACE_FIELD_PROJECT_ID: project_id,
                TRACE_FIELD_CONTENT_TYPE: TRACE_CONTENT_TYPE_CAROUSEL,
            },
        )

    return _trace


def cover_ideas_trace(user_id: str) -> AbstractContextManager[object]:
    """The Langfuse phase trace of one "Mais ideias" call for ``user_id``."""
    return propagate_attributes(
        metadata={
            TRACE_FIELD_PHASE: TRACE_PHASE_COVER_PROMPT_IDEAS,
            TRACE_FIELD_AGENT_NAME: TRACE_AGENT_COVER_PROMPT_IDEAS,
            TRACE_FIELD_USER_ID: user_id,
            TRACE_FIELD_CONTENT_TYPE: TRACE_CONTENT_TYPE_CAROUSEL,
        },
    )


class EmptyIdeasAnswerError(ValueError):
    """The model answered no content (e.g. its whole token budget went to reasoning)."""


class CoverIdeasCompletion:
    """The fast chat model with the ideas' token cap and temperature bound."""

    def __init__(self, chat_model: BaseChatModel) -> None:
        self._bound = chat_model.bind(
            temperature=IDEAS_TEMPERATURE, max_tokens=IDEAS_MAX_TOKENS
        )

    async def complete(self, prompt: str) -> str:
        """The model's text answer to ``prompt``, as a Langfuse generation.

        An answer with no content raises ``EmptyIdeasAnswerError``, a model failure
        the service logs.
        """
        message = await self._bound.ainvoke(
            [HumanMessage(content=prompt)], get_langfuse_runnable_config()
        )
        answer = str(message.content)
        if not answer.strip():
            raise EmptyIdeasAnswerError
        return answer


__all__ = [
    "CoverIdeasCompletion",
    "EmptyIdeasAnswerError",
    "cover_ideas_prompt",
    "cover_ideas_prompts",
    "cover_ideas_trace",
    "cover_scene_prompt",
    "cover_scene_trace",
]
