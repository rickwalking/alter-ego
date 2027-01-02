"""The carousel's quality rubric in prompts: drafting guidance and the 0-100 judge.

``render_rubric_criteria`` is the block every content-draft prompt ends with;
``CarouselRubricJudge`` scores the drafted slides against the same criteria in
one structured-JSON call on one model (no re-roll, repair or fallback).
A criterion's ``prompt_template`` is shown as guidance with its ``{content}`` /
``{sources}`` placeholders dropped.
"""

from __future__ import annotations

import re

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage

from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.agents.prompts.team_notes import with_note
from rag_backend.domain.carousel_rubric_scoring import build_rubric_evaluation
from rag_backend.domain.constants.carousel_rubric import (
    ERR_RUBRIC_SCORES_INVALID,
    RUBRIC_MAX_CRITERIA,
    RUBRIC_PROMPT_CRITERIA,
    RUBRIC_PROMPT_DOMAIN,
    RUBRIC_PROMPT_EVALUATE,
    RUBRIC_PROMPT_VERSION,
    RUBRIC_PROMPT_VERSION_AGAIN,
    RUBRIC_PROMPT_VERSION_SLIDES,
    RUBRIC_PROMPT_VERSION_SOURCED,
)
from rag_backend.domain.models.carousel_rubric import (
    CarouselRubric,
    CarouselRubricEvaluation,
    EarlierReview,
    JudgedCriterion,
    RubricJudgeRequest,
)
from rag_backend.domain.rubric_scoring import threshold_percent
from rag_backend.infrastructure.external.routed_chat_model import RoutedChatModel
from rag_backend.infrastructure.llm.json_utils import extract_json
from rag_backend.infrastructure.monitoring_langfuse import get_langfuse_runnable_config

_PLACEHOLDER = re.compile(r"\{(content|sources)\}")
_RUN_DETAIL = "rubric scores"


def rubric_prompt_rows(rubric: CarouselRubric) -> list[dict[str, object]]:
    """The criteria as the prompt templates read them, hardened like any user text.

    Name, description and guidance go through ``sanitize_llm_input`` (injection
    phrases and markup stripped, length capped), at most ``RUBRIC_MAX_CRITERIA``.
    """
    return [
        {
            "id": sanitize_llm_input(str(criterion["id"])),
            "name": sanitize_llm_input(str(criterion["name"])),
            "description": sanitize_llm_input(str(criterion.get("description", ""))),
            "scale": str(criterion.get("scoring_scale", "")),
            "threshold": round(threshold_percent(criterion)),
            "guidance": sanitize_llm_input(
                _PLACEHOLDER.sub("", str(criterion.get("prompt_template", "")))
            ),
        }
        for criterion in rubric.criteria[:RUBRIC_MAX_CRITERIA]
    ]


def render_rubric_criteria(rubric: CarouselRubric) -> str:
    """The rubric block appended to a content-draft prompt."""
    text, _config = render_prompt(
        RUBRIC_PROMPT_DOMAIN,
        RUBRIC_PROMPT_CRITERIA,
        variables={
            "rubric_name": sanitize_llm_input(rubric.name),
            "criteria": rubric_prompt_rows(rubric),
        },
        version=RUBRIC_PROMPT_VERSION,
    )
    return text.strip()


def _slides(raw: object) -> tuple[int, ...]:
    """The slide numbers of an answer, in order; anything else is left out."""
    given = raw if isinstance(raw, list) else []
    return tuple(sorted({each for each in given if type(each) is int and each > 0}))


def _earlier_rows(earlier: EarlierReview | None) -> list[dict[str, object]]:
    """The last review as the prompt reads it, hardened like any other text."""
    return [
        {
            "id": sanitize_llm_input(each.criterion_id),
            "score": each.score,
            "passed": each.passed,
            "feedback": sanitize_llm_input(each.feedback),
            "slides": list(each.slides),
        }
        for each in (earlier.criteria if earlier else ())
    ]


def _prompt_version(request: RubricJudgeRequest) -> str:
    if request.earlier is not None:
        return RUBRIC_PROMPT_VERSION_AGAIN
    if request.names_slides:
        return RUBRIC_PROMPT_VERSION_SLIDES
    return RUBRIC_PROMPT_VERSION_SOURCED if request.passages else RUBRIC_PROMPT_VERSION


def _answer(item: object) -> JudgedCriterion:
    if not isinstance(item, dict):
        raise TypeError(ERR_RUBRIC_SCORES_INVALID)
    score = item.get("score")
    if isinstance(score, bool) or not isinstance(score, int | float):
        raise TypeError(ERR_RUBRIC_SCORES_INVALID)
    return JudgedCriterion(
        criterion_id=str(item.get("id", "")),
        score=float(score),
        feedback=str(item.get("feedback", "")),
        slides=_slides(item.get("slides")),
    )


def parse_judge_answer(raw: str) -> tuple[list[JudgedCriterion], str]:
    """The judge's criteria and overall feedback; ``ValueError`` / ``TypeError`` when malformed."""
    payload = extract_json(raw)
    if not isinstance(payload, dict) or not isinstance(payload.get("criteria"), list):
        raise TypeError(ERR_RUBRIC_SCORES_INVALID)
    answers = [_answer(item) for item in payload["criteria"]]
    return answers, str(payload.get("feedback", ""))


def single_attempt_model(llm: BaseChatModel) -> BaseChatModel:
    """The judge's model: a routed role's primary alone (no retries, no fallback)."""
    return llm.primary if isinstance(llm, RoutedChatModel) else llm


class CarouselRubricJudge:
    """Scores a carousel's drafted slides against its rubric (0-100).

    One attempt on one model: no re-roll, no repair round-trip, no fallback, so
    a scoring costs exactly one call. The caller bounds it with a timeout.
    """

    def __init__(self, llm: BaseChatModel) -> None:
        self._llm = single_attempt_model(llm)

    async def score(self, request: RubricJudgeRequest) -> CarouselRubricEvaluation:
        """One judge call; raises on a provider error or an unusable answer."""
        rubric = request.rubric
        prompt, _config = render_prompt(
            RUBRIC_PROMPT_DOMAIN,
            RUBRIC_PROMPT_EVALUATE,
            variables={
                "rubric_name": sanitize_llm_input(rubric.name),
                "criteria": rubric_prompt_rows(rubric),
                "content": request.content,
                "passages": request.passages,
                "earlier": _earlier_rows(request.earlier),
                "changed": sorted(request.earlier.changed) if request.earlier else [],
            },
            version=_prompt_version(request),
        )
        response = await self._llm.ainvoke(
            [HumanMessage(content=with_note(request.note, prompt))],
            get_langfuse_runnable_config(_RUN_DETAIL),
        )
        answers, feedback = parse_judge_answer(str(response.content))
        return build_rubric_evaluation(rubric, answers, feedback)


__all__ = [
    "CarouselRubricJudge",
    "parse_judge_answer",
    "render_rubric_criteria",
    "rubric_prompt_rows",
    "single_attempt_model",
]
