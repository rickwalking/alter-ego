"""Outline generation agent with human-editable output (AI-007)."""

from __future__ import annotations

import json
from collections.abc import Callable

from langchain_core.language_models import BaseChatModel

from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.agents.llm_json_retry import JsonRetryPolicy, ainvoke_json
from rag_backend.agents.pov_outline_mixin import PovOutlineMixin, parse_pov_outline
from rag_backend.agents.prompts.registry import render_scoped_prompt
from rag_backend.application.services.carousel.instruction_context_loader import (
    CarouselInstructionContextLoader,
    InstructionContextRequest,
)
from rag_backend.application.services.carousel.outline_normalize import (
    normalize_editorial_outline,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
    render_presentation_policy_context,
)
from rag_backend.domain.citations import (
    ERR_OUTLINE_CITATION_MISSING,
    uncited_positions,
)
from rag_backend.domain.constants.ai_agents import ERR_INVALID_JSON
from rag_backend.domain.constants.carousel import CAROUSEL_PROMPT_VERSION_V3
from rag_backend.domain.constants.carousel_workflow import PHASE_OUTLINE
from rag_backend.domain.constants.prompt_packs import PromptCapability
from rag_backend.domain.models.pov_prompts import (
    PovHookRequest,
    PovOutlineRequest,
    PovThesis,
    SizedOutlineRequest,
    SlidePolicyContext,
)
from rag_backend.domain.models.prompt_scope import LEGACY_SCOPE, PromptScope
from rag_backend.domain.prompt_trace import prompt_trace
from rag_backend.infrastructure.cache.ai_response_cache import get_ai_response_cache
from rag_backend.infrastructure.llm.json_utils import extract_json
from rag_backend.infrastructure.logging import get_logger

logger = get_logger()


def _outline_instruction(
    sizing: SlidePolicyContext | None,
) -> InstructionContextRequest:
    """The outline instruction request, sized to the project's contract."""
    if sizing is None:
        return InstructionContextRequest(
            phase=PHASE_OUTLINE, locale="pt", prompt_version=CAROUSEL_PROMPT_VERSION_V3
        )
    return InstructionContextRequest(
        phase=PHASE_OUTLINE,
        locale="pt",
        prompt_version=CAROUSEL_PROMPT_VERSION_V3,
        policy_version=sizing.policy_version,
        slide_count=sizing.slide_count,
        pack=sizing.prompts.pack,
    )


def _sized_parser(
    sizing: SlidePolicyContext,
) -> Callable[[str], list[dict[str, object]]]:
    """The parser of a role outline.

    When the contract asks for citations, an outline that leaves a rule without a
    known source does not parse: the model is asked again and the answer is not
    cached, so the gap never reaches the outline approval.
    """
    if not sizing.known_sources:
        return parse_pov_outline

    def parse(raw: str) -> list[dict[str, object]]:
        slides = parse_pov_outline(raw)
        missing = uncited_positions(slides, sizing.roles, sizing.known_sources)
        if missing:
            raise ValueError(ERR_OUTLINE_CITATION_MISSING.format(missing))
        return slides

    return parse


class OutlineAgent(PovOutlineMixin):
    """Generates human-editable carousel outlines and POV outlines."""

    def __init__(self, llm: BaseChatModel, model_id: str = "outline-agent") -> None:
        self.llm = llm
        self.model_id = model_id
        self._cache = get_ai_response_cache()
        self._instruction_loader = CarouselInstructionContextLoader()

    async def generate_outline_for(
        self, request: SizedOutlineRequest
    ) -> list[dict[str, object]]:
        """``generate_outline`` from one request object (the mode-aware caller)."""
        return await self.generate_outline(
            request.topic,
            request.audience,
            request.brief,
            request.sources,
            sizing=request.sizing,
            prompts=request.prompts,
        )

    async def generate_outline(
        self,
        topic: str,
        audience: str,
        brief: str,
        sources: list[str],
        *,
        sizing: SlidePolicyContext | None = None,
        prompts: PromptScope = LEGACY_SCOPE,
    ) -> list[dict[str, object]]:
        """Generate a slide-by-slide outline.

        ``sizing`` (role contracts) targets the project's contract and
        deck size; without it the outline keeps the default fixed contract, with the
        fixed prompt of the project's pack (``prompts``).

        A sized (role) outline is returned raw: the caller stamps the roles by position
        and normalizes, so the legacy seven-slide trim never runs, and the prompt lists
        the contract roles in order. An empty response is re-rolled, a malformed one
        repaired, and only what parsed is cached, since an unparseable raw would poison
        every retry for the cache TTL.
        """
        topic = sanitize_llm_input(topic)
        audience = sanitize_llm_input(audience)
        brief = sanitize_llm_input(brief)
        safe_sources = "\n".join(sanitize_llm_input(s) for s in sources)

        instruction = self._instruction_loader.load(_outline_instruction(sizing))
        policy = load_presentation_policy(instruction.policy_version)
        slide_count = sizing.slide_count if sizing else policy.slide_count
        policy_context = (
            sizing.policy_context
            if sizing and sizing.policy_context
            else render_presentation_policy_context(policy)
        )
        parse = _sized_parser(sizing) if sizing else self._parse_outline
        prompt = render_scoped_prompt(
            sizing.prompts if sizing else prompts,
            PromptCapability.OUTLINE if sizing else PromptCapability.OUTLINE_FIXED,
            {
                "roles": list(sizing.roles) if sizing else [],
                "topic": topic,
                "audience": audience,
                "brief": brief,
                "sources": safe_sources or "None",
                "locale": "pt",
                "phase": PHASE_OUTLINE,
                "slide_count": slide_count,
                "presentation_policy_context": policy_context,
                "persona_context": "",
                "revision_notes": "",
            },
        )
        full_prompt = f"{instruction.instruction}\n\n{prompt.text}"
        cached = self._cached_raw(full_prompt, parse)
        if cached is not None:
            return parse(cached)

        with prompt_trace(prompt.trace):
            outline, raw = await ainvoke_json(
                self.llm,
                full_prompt,
                JsonRetryPolicy(
                    parse=parse,
                    agent="outline",
                    model_id=self.model_id,
                ),
            )
        self._cache.set(full_prompt, self.model_id, raw)
        return outline

    def _cached_raw(
        self, prompt: str, parse: Callable[[str], list[dict[str, object]]]
    ) -> str | None:
        """Return a cached response only while it still parses, evicting poison.

        An entry written by an older deploy (or any response that stopped being
        parseable) is dropped so the caller falls through to a fresh LLM call
        instead of replaying the failure until the TTL expires.
        """
        cached = self._cache.get(prompt, self.model_id)
        if cached is None:
            return None
        try:
            parse(cached)
        except (ValueError, TypeError):
            self._cache.delete(prompt, self.model_id)
            logger.warning(
                "outline_poisoned_cache_evicted",
                model_id=self.model_id,
            )
            return None
        return cached

    def _parse_outline(self, raw: str) -> list[dict[str, object]]:
        try:
            data = extract_json(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(ERR_INVALID_JSON) from exc
        if not isinstance(data, list):
            raise TypeError(ERR_INVALID_JSON)
        outline: list[dict[str, object]] = [
            item for item in data if isinstance(item, dict)
        ]
        return normalize_editorial_outline(outline)


__all__ = [
    "OutlineAgent",
    "PovHookRequest",
    "PovOutlineRequest",
    "PovThesis",
    "SlidePolicyContext",
]
