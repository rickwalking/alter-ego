"""Prompt ideas for a new cover photo ("Mais ideias") on the fast LLM queue.

The curated catalogue comes first in the create form; this service backs
"Mais ideias" with prompts tailored to the carousel topic and the slide palette.
Only the topic and the palette reach the model. The ideas come from concurrent
calls, one per prompt of the ports (``cover_ideas_rounds``), and every idea is
re-checked (``cover_ideas_parsing``). Fewer than ``IDEA_MIN_COUNT`` usable ideas
after both rounds raises :class:`CoverPromptIdeasError`. Nothing is stored.

An automatic cover asks the same service for one ``scene``: the first object
idea with every choice named that its rules allow, or None. Its calls run one
at a time, on the first prompt only.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Protocol

import structlog

from rag_backend.application.services.carousel.cover_ideas_parsing import (
    parse_ideas,
    parse_scenes,
)
from rag_backend.application.services.carousel.cover_ideas_rounds import (
    IdeasLimits,
    collect_ideas,
)
from rag_backend.application.services.carousel.cover_scene_rules import SceneRules
from rag_backend.domain.constants.cover_prompt_ideas import (
    ERR_COVER_PROMPT_IDEAS_UNAVAILABLE,
    IDEA_ATTEMPTS,
    IDEA_MIN_COUNT,
    IDEAS_TIMEOUT_SECONDS,
    LOG_COVER_IDEAS_CALL_FAILED,
    NO_PALETTE_HINT,
    IdeaLocale,
)
from rag_backend.domain.constants.palette_types import PaletteMode
from rag_backend.domain.models.cover_scene import CoverScene

logger = structlog.get_logger(__name__)


class CoverIdeasLLM(Protocol):
    """The completion port: the fast chat model with the cap and temperature bound."""

    async def complete(self, prompt: str) -> str: ...


IdeasPromptRenderer = Callable[[str, str, IdeaLocale], str]
IdeasTraceScope = Callable[[str], AbstractContextManager[object]]


class CoverPromptIdeasError(RuntimeError):
    """Not enough ideas could be produced; ``code`` is the API detail."""

    def __init__(self, code: str = ERR_COVER_PROMPT_IDEAS_UNAVAILABLE) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class CoverIdeasPorts:
    """The LLM, the prompt renderer (topic, palette line, locale) and the trace.

    ``more_prompts`` are the ideas' further concurrent calls, one per renderer; a
    scene does not use them. ``timeout_seconds`` bounds each call; None is the
    interactive default.
    """

    llm: CoverIdeasLLM
    render_prompt: IdeasPromptRenderer
    trace: IdeasTraceScope
    timeout_seconds: float | None = None
    more_prompts: tuple[IdeasPromptRenderer, ...] = ()


@dataclass(frozen=True)
class CoverIdeasPalette:
    """The slide palette the ideas should suit (strict hex, already validated)."""

    name: str
    mode: PaletteMode
    background: str
    primary: str
    accent: str

    def describe(self) -> str:
        """One line for the prompt: name, mode and the three colours."""
        return (
            f"{self.name}: {self.mode.value} background {self.background}, "
            f"primary {self.primary}, accent {self.accent}"
        )


@dataclass(frozen=True)
class CoverIdeasRequest:
    """The carousel topic, its palette (or none), the UI language and the caller."""

    topic: str
    palette: CoverIdeasPalette | None
    locale: IdeaLocale
    user_id: str


class CoverPromptIdeasService:
    """Turn a topic and a palette into prompt ideas for a new cover photo."""

    def __init__(self, ports: CoverIdeasPorts) -> None:
        self._ports = ports

    async def suggest(self, request: CoverIdeasRequest) -> list[str]:
        """Three to six distinct ideas; raises :class:`CoverPromptIdeasError`."""
        renderers = (self._ports.render_prompt, *self._ports.more_prompts)
        prompts = [self._prompt(request, render) for render in renderers]

        async def _ask(call: int, seconds: float) -> str:
            return await self._answer(prompts[call], seconds)

        with self._ports.trace(request.user_id):
            ideas = await collect_ideas(
                len(prompts), _ask, IdeasLimits(call_seconds=self._call_seconds())
            )
        if len(ideas) < IDEA_MIN_COUNT:
            raise CoverPromptIdeasError
        return ideas

    async def scene(
        self, request: CoverIdeasRequest, rules: SceneRules
    ) -> CoverScene | None:
        """The first scene ``rules`` allow; None after two answers without one."""
        prompt = self._prompt(request, self._ports.render_prompt)
        seconds = self._call_seconds()
        with self._ports.trace(request.user_id):
            for _ in range(IDEA_ATTEMPTS):
                for scene in parse_scenes(await self._answer(prompt, seconds)):
                    if rules.allows(scene):
                        return scene
        return None

    def _call_seconds(self) -> float:
        return self._ports.timeout_seconds or IDEAS_TIMEOUT_SECONDS

    @staticmethod
    def _prompt(request: CoverIdeasRequest, render: IdeasPromptRenderer) -> str:
        palette = request.palette.describe() if request.palette else NO_PALETTE_HINT
        return render(request.topic, palette, request.locale)

    async def _answer(self, prompt: str, seconds: float) -> str:
        """The model's answer, or "" when it fails or times out (counts as no ideas)."""
        try:
            answer = await asyncio.wait_for(
                self._ports.llm.complete(prompt),
                timeout=seconds,
            )
        except Exception as exc:
            logger.warning(LOG_COVER_IDEAS_CALL_FAILED, error=type(exc).__name__)
            return ""
        return answer or ""


__all__ = [
    "CoverIdeasLLM",
    "CoverIdeasPalette",
    "CoverIdeasPorts",
    "CoverIdeasRequest",
    "CoverPromptIdeasError",
    "CoverPromptIdeasService",
    "parse_ideas",
    "parse_scenes",
]
