"""Shared JSON-response retry policy for carousel agents.

Live 2026-09-14: GLM 5.2 returned empty content on the outline phase (its
reasoning consumed 31999 of 32000 tokens) and again on the content phase. Both
agents failed the whole workflow on that single bad response, while
``source_synthesis_agent`` survived the same class of
failure because it retries. This module carries that tolerance to every caller.

Two distinct failures need two different remedies:

* **Empty content** is a sampling tail event, so there is nothing to repair —
  re-roll the original call. Evidence: the outline prompt that burned 31999
  reasoning tokens used 7548 on the very next attempt and parsed cleanly.
* **Malformed but present** output can be fixed by the model itself, so hand it
  back with ``JSON_REPAIR_PROMPT`` (the repair round-trip).

Each remedy costs at most one extra call, and only on the failure path.

when both remedies are exhausted on a role-routed model, the whole
call is re-issued on its fallback model before giving up.

each model gets ``LLM_ATTEMPTS_PER_MODEL`` attempts (each one a fresh
call plus the re-roll and repair above) before the call moves to the fallback.
Prod 2026-10-16: one prose caption from the fast model failed a whole content
phase.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Generic, TypeVar, cast

from langchain_core.language_models import LanguageModelInput
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.runnables import Runnable

from rag_backend.domain.constants.ai_agents import ERR_INVALID_JSON
from rag_backend.infrastructure.config.llm_routing_constants import (
    FALLBACK_REASON_BAD_JSON,
    LLM_ATTEMPTS_PER_MODEL,
    LOG_LLM_JSON_FALLBACK_USED,
    LOG_LLM_JSON_RETRY,
)
from rag_backend.infrastructure.external.routed_chat_model import (
    fallback_runnable_for,
)
from rag_backend.infrastructure.llm.json_utils import JSON_REPAIR_PROMPT
from rag_backend.infrastructure.logging import get_logger
from rag_backend.infrastructure.monitoring_langfuse import get_langfuse_runnable_config

T = TypeVar("T")

logger = get_logger()

_LOG_PREVIEW_CHARS = 500


class AnswerRefusedError(ValueError):
    """Valid JSON that breaks a rule; ``repair`` tells the model what to change.

    ``code`` is a short safe code, so the owner sees why the phase failed.
    """

    def __init__(self, code: str, repair: str) -> None:
        super().__init__(code)
        self.repair = repair


@dataclass(frozen=True)
class JsonRetryPolicy(Generic[T]):
    """How to parse a response and how to describe it in logs."""

    parse: Callable[[str], T]
    agent: str
    model_id: str
    run_detail: str = ""


async def ainvoke_json(
    runnable: Runnable[LanguageModelInput, BaseMessage],
    prompt: str,
    policy: JsonRetryPolicy[T],
) -> tuple[T, str]:
    """Return the parsed response and the raw text that produced it.

    Raises ``ValueError(ERR_INVALID_JSON)`` only after both the re-roll and the
    repair round-trip have been exhausted (on the primary and, on the
    fallback model when one exists), so callers keep their existing contract.
    """
    try:
        return await _attempts_on(runnable, prompt, policy)
    except (ValueError, TypeError):
        fallback = fallback_runnable_for(runnable)
        if fallback is None:
            raise
        logger.warning(
            LOG_LLM_JSON_FALLBACK_USED,
            agent=policy.agent,
            model_id=policy.model_id,
            reason=FALLBACK_REASON_BAD_JSON,
        )
    return await _attempts_on(fallback, prompt, policy)


async def _attempts_on(
    runnable: Runnable[LanguageModelInput, BaseMessage],
    prompt: str,
    policy: JsonRetryPolicy[T],
) -> tuple[T, str]:
    """``LLM_ATTEMPTS_PER_MODEL`` tries on one model; the last failure raises."""
    for attempt in range(1, LLM_ATTEMPTS_PER_MODEL):
        try:
            return await _ainvoke_json_on(runnable, prompt, policy)
        except (ValueError, TypeError):
            logger.warning(
                LOG_LLM_JSON_RETRY,
                agent=policy.agent,
                model_id=policy.model_id,
                attempt=attempt,
            )
    return await _ainvoke_json_on(runnable, prompt, policy)


async def _ainvoke_json_on(
    runnable: Runnable[LanguageModelInput, BaseMessage],
    prompt: str,
    policy: JsonRetryPolicy[T],
) -> tuple[T, str]:
    """Re-roll an empty response, repair a malformed one (one model)."""
    raw = await _ainvoke_once(runnable, prompt, policy)
    if not raw.strip():
        logger.warning(
            "llm_empty_response_rerolling",
            agent=policy.agent,
            model_id=policy.model_id,
        )
        raw = await _ainvoke_once(runnable, prompt, policy)
        if not raw.strip():
            logger.warning(
                "llm_empty_response_after_reroll",
                agent=policy.agent,
                model_id=policy.model_id,
            )
            raise ValueError(ERR_INVALID_JSON)
    try:
        return policy.parse(raw), raw
    except (ValueError, TypeError) as exc:
        request = exc.repair if isinstance(exc, AnswerRefusedError) else ""
        logger.warning(
            "llm_json_parse_failed_attempt_1",
            agent=policy.agent,
            model_id=policy.model_id,
            raw_response=raw[:_LOG_PREVIEW_CHARS],
        )
    messages: list[BaseMessage] = [
        AIMessage(content=raw),
        HumanMessage(content=request or JSON_REPAIR_PROMPT),
    ]
    repaired = await _arequest_repair(runnable, messages, policy)
    try:
        return policy.parse(repaired), repaired
    except (ValueError, TypeError):
        logger.exception(
            "llm_json_parse_failed_attempt_2",
            agent=policy.agent,
            model_id=policy.model_id,
            repair_response=repaired[:_LOG_PREVIEW_CHARS],
        )
        raise


async def _ainvoke_once(
    runnable: Runnable[LanguageModelInput, BaseMessage],
    prompt: str,
    policy: JsonRetryPolicy[T],
) -> str:
    messages: list[BaseMessage] = [HumanMessage(content=prompt)]
    response = await runnable.ainvoke(
        messages,
        get_langfuse_runnable_config(policy.run_detail or None),
    )
    return cast(str, response.content)


async def _arequest_repair(
    runnable: Runnable[LanguageModelInput, BaseMessage],
    messages: list[BaseMessage],
    policy: JsonRetryPolicy[T],
) -> str:
    """Ask the model to correct its own answer.

    A transport failure during the repair is folded into the same
    ``ValueError`` contract as a failed parse, so no new 500 path appears.
    """
    try:
        response = await runnable.ainvoke(
            messages,
            get_langfuse_runnable_config(policy.run_detail or None),
        )
    except Exception as exc:
        logger.warning(
            "llm_json_repair_call_failed",
            agent=policy.agent,
            model_id=policy.model_id,
            error=str(exc),
        )
        raise ValueError(ERR_INVALID_JSON) from exc
    return cast(str, response.content)


@dataclass(frozen=True)
class JsonRetryAnswers:
    """``ainvoke_json`` on one model, as the application's injected JSON caller.

    Structurally the application's ``JsonAnswers`` port: the orchestrator injects it
    so application code gets the retries and the fallback without importing agents.
    """

    runnable: Runnable[LanguageModelInput, BaseMessage]
    agent: str

    async def __call__(self, prompt: str, parse: Callable[[str], T]) -> T:
        """The answer parsed by ``parse`` after the re-roll, repair and fallback."""
        parsed, _raw = await ainvoke_json(
            self.runnable,
            prompt,
            JsonRetryPolicy(parse=parse, agent=self.agent, model_id=self.agent),
        )
        return parsed


__all__ = [
    "AnswerRefusedError",
    "JsonRetryAnswers",
    "JsonRetryPolicy",
    "ainvoke_json",
]
