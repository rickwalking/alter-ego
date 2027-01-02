"""The researcher reads its own sources, and a person's feedback on them."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import asdict
from typing import TypeVar

from langchain_core.language_models import BaseChatModel

from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.agents.llm_json_retry import JsonRetryPolicy, ainvoke_json
from rag_backend.agents.prompts.delimiting import delimited
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.agents.research_material import MaterialTags, material
from rag_backend.domain.citations import source_ids
from rag_backend.domain.constants.ai_agents import ERR_INVALID_JSON
from rag_backend.domain.models.research_judgement import (
    CORRECTION_MAX_CHARS,
    MAX_CORRECTIONS,
    MAX_RESEARCH_QUESTIONS,
    ResearchToJudge,
    ResearchToSettle,
    ResearchWish,
    SettledResearch,
    SourceFit,
    WishMet,
)
from rag_backend.domain.run_work import site_of
from rag_backend.infrastructure.llm.json_utils import extract_json

T = TypeVar("T")

AGENT_RESEARCH_JUDGE = "research_judge"
_DOMAIN, _VERSION, _SETTLE_VERSION = "research_judge", "v1", "v3"
_HOME_VERSION, _BUSINESS_VERSION = "v4", "v5"
_TAGS = MaterialTags(facts="facts", page="page")
_BEGINNING_CHARS = 700
_QUESTION_CHARS = 120
_NO_TEXT = "-"


def _data(text: str, tag: str) -> str:
    return delimited(sanitize_llm_input(text) or _NO_TEXT, tag)


def _listed(sources: list[dict[str, str]]) -> str:
    lines: list[str] = []
    for name, source in zip(source_ids(len(sources)), sources, strict=True):
        beginning = " ".join(source.get("content", "").split())[:_BEGINNING_CHARS]
        site = site_of(source.get("url", "")) or _NO_TEXT
        lines.append(f"[{name}] {source.get('title', '')} | {site} | {beginning}")
    return delimited("\n".join(map(sanitize_llm_input, lines)) or _NO_TEXT, "sources")


def _variables(request: ResearchToJudge) -> dict[str, object]:
    return {
        "topic": _data(request.topic, "topic"),
        "brief": _data(request.brief, "brief"),
        "sources": _listed(request.sources),
        "max_questions": MAX_RESEARCH_QUESTIONS,
        **(asdict(request.home) if request.home else {"country": "", "language": ""}),
    }


def _version(request: ResearchToJudge) -> str:
    return _HOME_VERSION if request.home else _VERSION


def _fit_version(request: ResearchToJudge) -> str:
    return _BUSINESS_VERSION if request.business else _version(request)


def _object(raw: str) -> dict[str, object]:
    try:
        data = extract_json(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(ERR_INVALID_JSON) from exc
    if not isinstance(data, dict):
        raise TypeError(ERR_INVALID_JSON)
    return data


def _positions(raw: object, count: int) -> frozenset[int]:
    if not isinstance(raw, list):
        raise TypeError(ERR_INVALID_JSON)
    return frozenset(
        position
        for position, name in enumerate(source_ids(count))
        if name in {str(each).strip("[] ") for each in raw}
    )


def _questions(raw: object) -> tuple[str, ...]:
    texts = (
        [each for each in raw if isinstance(each, str)] if isinstance(raw, list) else []
    )
    cleaned = [" ".join(text.replace('"', " ").split()) for text in texts]
    short = [text[:_QUESTION_CHARS] for text in cleaned if text]
    return tuple(dict.fromkeys(short))[:MAX_RESEARCH_QUESTIONS]


def _fit(raw: str, count: int) -> SourceFit:
    data = _object(raw)
    return SourceFit(
        about=_positions(data.get("about"), count),
        questions=_questions(data.get("questions")),
        primary=_positions(data.get("primary") or [], count),
        neutral=_positions(data.get("neutral") or [], count),
        rivals=_positions(data.get("rivals") or [], count),
        is_ruled=data.get("ruled") is True,
    )


def _corrections(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, list):
        raise TypeError(ERR_INVALID_JSON)
    texts = (" ".join(each.split()) for each in raw if isinstance(each, str))
    cleaned = (sanitize_llm_input(text)[:CORRECTION_MAX_CHARS] for text in texts)
    return tuple(dict.fromkeys(each for each in cleaned if each))[:MAX_CORRECTIONS]


def _settled(raw: str) -> SettledResearch:
    data = _object(raw)
    said = data.get("said")
    return SettledResearch(
        corrections=_corrections(data.get("corrections")),
        met=WishMet(str(data.get("met") or WishMet.ALL)),
        said=sanitize_llm_input(said) if isinstance(said, str) else "",
    )


def _policy(parse: Callable[[str], T]) -> JsonRetryPolicy[T]:
    return JsonRetryPolicy(
        parse=parse, agent=AGENT_RESEARCH_JUDGE, model_id=AGENT_RESEARCH_JUDGE
    )


class ResearchJudge:
    """Judges sources and reads feedback with one model."""

    def __init__(self, llm: BaseChatModel) -> None:
        self._llm = llm

    async def fit(self, request: ResearchToJudge) -> SourceFit:
        """Which sources are about the topic and, for a company, who stands behind them."""
        prompt, _model = render_prompt(
            _DOMAIN,
            "fit",
            {
                **_variables(request),
                "wish": request.wish and _data(request.wish, "wish"),
                "business": _data(request.business, "company"),
            },
            version=_fit_version(request),
        )

        def parse(raw: str) -> SourceFit:
            return _fit(raw, len(request.sources))

        fit, _raw = await ainvoke_json(self._llm, prompt, _policy(parse))
        return fit

    async def read_wish(self, request: ResearchToJudge) -> ResearchWish:
        """What the person who wrote ``request.wish`` wants done."""
        prompt, _model = render_prompt(
            _DOMAIN,
            "wish",
            {**_variables(request), "feedback": _data(request.wish, "feedback")},
            version=_version(request),
        )

        def parse(raw: str) -> ResearchWish:
            data = _object(raw)
            said = data.get("said")
            return ResearchWish(
                remove=_positions(data.get("remove") or [], len(request.sources)),
                questions=_questions(data.get("questions")),
                summarize_again=data.get("summarize_again") is True,
                said=sanitize_llm_input(said) if isinstance(said, str) else "",
            )

        wish, _raw = await ainvoke_json(self._llm, prompt, _policy(parse))
        return wish

    async def settle(self, request: ResearchToSettle) -> SettledResearch:
        """What the texts must respect, and what the research has of a wish."""
        earlier = "\n".join(f"- {each}" for each in request.earlier)
        prompt, _model = render_prompt(
            _DOMAIN,
            "settle",
            {
                "topic": _data(request.topic, "topic"),
                "brief": _data(request.brief, "brief"),
                **material(request.facts, request.pages, _TAGS),
                "earlier": earlier and _data(earlier, "corrections"),
                "feedback": request.wish and _data(request.wish, "feedback"),
                "max_corrections": MAX_CORRECTIONS,
            },
            version=_SETTLE_VERSION,
        )
        found, _raw = await ainvoke_json(self._llm, prompt, _policy(_settled))
        return found


__all__ = ["AGENT_RESEARCH_JUDGE", "ResearchJudge"]
