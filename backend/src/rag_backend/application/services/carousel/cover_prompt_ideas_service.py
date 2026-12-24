"""Prompt ideas for a new cover photo ("Mais ideias"): one fast-queue LLM call.

The curated catalogue comes first in the create form; this service backs
"Mais ideias" with prompts tailored to the carousel topic and the slide palette.
Only the topic and the palette reach the model. The
answer is JSON ``{"ideas": [...]}`` and every idea is re-checked here: a string of
``IDEA_MIN_LEN``-``IDEA_MAX_LEN`` characters once whitespace is collapsed, without
markup characters or hex codes, not repeating another idea, and (for the v2
object ideas) not repeating another idea's location and pose. Fewer than ``IDEA_MIN_COUNT`` usable
ideas gets one more call; still fewer, or any LLM failure with nothing kept, raises
:class:`CoverPromptIdeasError`. Nothing is stored.

An automatic cover asks the same service for one ``scene``: the first object
idea with every choice named that its rules allow, or None.
"""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Protocol

import structlog

from rag_backend.application.services.blog.ai_envelope import strip_code_fence
from rag_backend.application.services.carousel.cover_scene_rules import SceneRules
from rag_backend.domain.constants.cover_prompt_ideas import (
    ERR_COVER_PROMPT_IDEAS_UNAVAILABLE,
    IDEA_ATTEMPTS,
    IDEA_FORBIDDEN_CHARS,
    IDEA_HEX_PATTERN,
    IDEA_MAX_COUNT,
    IDEA_MAX_LEN,
    IDEA_MIN_COUNT,
    IDEA_MIN_LEN,
    IDEAS_TIMEOUT_SECONDS,
    KEY_IDEA_ANGLE,
    KEY_IDEA_LIGHT,
    KEY_IDEA_LOCATION,
    KEY_IDEA_POSE,
    KEY_IDEA_PROMPT,
    KEY_IDEA_WARDROBE,
    KEY_IDEAS,
    LOG_COVER_IDEAS_CALL_FAILED,
    NO_PALETTE_HINT,
    IdeaLocale,
)
from rag_backend.domain.constants.cover_scene import (
    SCENE_FIELD_MAX_LEN,
    SCENE_FIELD_MIN_LEN,
)
from rag_backend.domain.constants.palette_types import PaletteMode
from rag_backend.domain.models.cover_scene import CoverScene

logger = structlog.get_logger(__name__)

_HEX = re.compile(IDEA_HEX_PATTERN)
_IDEA_LENGTHS = (IDEA_MIN_LEN, IDEA_MAX_LEN)
_FIELD_LENGTHS = (SCENE_FIELD_MIN_LEN, SCENE_FIELD_MAX_LEN)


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

    ``timeout_seconds`` bounds each call; None is the interactive default.
    """

    llm: CoverIdeasLLM
    render_prompt: IdeasPromptRenderer
    trace: IdeasTraceScope
    timeout_seconds: float | None = None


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


def _clean(raw: object, lengths: tuple[int, int] = _IDEA_LENGTHS) -> str | None:
    if not isinstance(raw, str):
        return None
    idea = " ".join(raw.split())
    shortest, longest = lengths
    if not shortest <= len(idea) <= longest:
        return None
    if any(char in idea for char in IDEA_FORBIDDEN_CHARS):
        return None
    if _HEX.search(idea):
        return None
    return idea


def _scene(item: dict[str, object]) -> tuple[str, str]:
    """The location and pose of an object idea, normalised for comparison."""
    location, pose = (
        " ".join(str(item.get(key, "")).casefold().split())
        for key in (KEY_IDEA_LOCATION, KEY_IDEA_POSE)
    )
    return location, pose


def _distinct_scenes(items: list[object]) -> list[object]:
    """The ideas minus any object idea repeating an earlier one's location and pose."""
    kept: list[object] = []
    seen: set[tuple[str, str]] = set()
    for item in items:
        if not isinstance(item, dict):
            kept.append(item)
            continue
        scene = _scene(item)
        if all(scene) and scene in seen:
            continue
        seen.add(scene)
        kept.append(item.get(KEY_IDEA_PROMPT))
    return kept


def _add_new(kept: list[str], fresh: list[str]) -> list[str]:
    """``kept`` plus the fresh ideas it does not hold yet (case-insensitive)."""
    merged = list(kept)
    seen = {idea.casefold() for idea in merged}
    for idea in fresh:
        if idea.casefold() not in seen:
            seen.add(idea.casefold())
            merged.append(idea)
    return merged[:IDEA_MAX_COUNT]


def _items(answer: str) -> list[object]:
    """The raw ideas of an LLM answer; [] if unparsable."""
    try:
        data = json.loads(strip_code_fence(answer))
    except json.JSONDecodeError:
        return []
    items = data.get(KEY_IDEAS) if isinstance(data, dict) else data
    return items if isinstance(items, list) else []


def parse_ideas(answer: str) -> list[str]:
    """The usable, distinct ideas of an LLM answer (at most six); [] if unparsable."""
    cleaned = [_clean(item) for item in _distinct_scenes(_items(answer))]
    return _add_new([], [idea for idea in cleaned if idea is not None])


def _cover_scene(item: object) -> CoverScene | None:
    """An object idea with its brief and every choice usable, else None."""
    if not isinstance(item, dict):
        return None
    prompt = _clean(item.get(KEY_IDEA_PROMPT))
    location = _clean(item.get(KEY_IDEA_LOCATION), _FIELD_LENGTHS)
    wardrobe = _clean(item.get(KEY_IDEA_WARDROBE), _FIELD_LENGTHS)
    pose = _clean(item.get(KEY_IDEA_POSE), _FIELD_LENGTHS)
    angle = _clean(item.get(KEY_IDEA_ANGLE), _FIELD_LENGTHS)
    light = _clean(item.get(KEY_IDEA_LIGHT), _FIELD_LENGTHS)
    if not (prompt and location and wardrobe and pose and angle and light):
        return None
    return CoverScene(
        location=location,
        wardrobe=wardrobe,
        pose=pose,
        angle=angle,
        light=light,
        prompt=prompt,
    )


def parse_scenes(answer: str) -> list[CoverScene]:
    """The complete scenes of an LLM answer, in order; [] if unparsable."""
    scenes = [_cover_scene(item) for item in _items(answer)]
    return [scene for scene in scenes if scene is not None]


class CoverPromptIdeasService:
    """Turn a topic and a palette into prompt ideas for a new cover photo."""

    def __init__(self, ports: CoverIdeasPorts) -> None:
        self._ports = ports

    async def suggest(self, request: CoverIdeasRequest) -> list[str]:
        """Three to six distinct ideas; raises :class:`CoverPromptIdeasError`."""
        prompt = self._prompt(request)
        ideas: list[str] = []
        with self._ports.trace(request.user_id):
            for _ in range(IDEA_ATTEMPTS):
                answer = await self._answer(prompt)
                ideas = _add_new(ideas, parse_ideas(answer))
                if len(ideas) >= IDEA_MIN_COUNT:
                    return ideas
        raise CoverPromptIdeasError

    async def scene(
        self, request: CoverIdeasRequest, rules: SceneRules
    ) -> CoverScene | None:
        """The first scene ``rules`` allow; None after two answers without one."""
        prompt = self._prompt(request)
        with self._ports.trace(request.user_id):
            for _ in range(IDEA_ATTEMPTS):
                for scene in parse_scenes(await self._answer(prompt)):
                    if rules.allows(scene):
                        return scene
        return None

    def _prompt(self, request: CoverIdeasRequest) -> str:
        palette = request.palette.describe() if request.palette else NO_PALETTE_HINT
        return self._ports.render_prompt(request.topic, palette, request.locale)

    async def _answer(self, prompt: str) -> str:
        """The model's answer, or "" when it fails or times out (counts as no ideas)."""
        try:
            answer = await asyncio.wait_for(
                self._ports.llm.complete(prompt),
                timeout=self._ports.timeout_seconds or IDEAS_TIMEOUT_SECONDS,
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
