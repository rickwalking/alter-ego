"""The planner changes its own slide plan after a person's feedback.

The model answers with the slides that change. Every other slide is copied from the
plan the person saw, so a round cannot rewrite what nobody asked for.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from functools import partial
from typing import Protocol

from langchain_core.language_models import BaseChatModel

from rag_backend.agents.input_sanitizer import (
    sanitize_llm_input,
    sanitize_source,
)
from rag_backend.agents.llm_json_retry import (
    AnswerRefusedError,
    JsonRetryPolicy,
    ainvoke_json,
)
from rag_backend.agents.pov_persona_context import pov_persona_context
from rag_backend.agents.prompts.delimiting import delimited
from rag_backend.agents.prompts.registry import render_prompt, with_team_notes
from rag_backend.domain.citations import (
    CITATION_KEY,
    CITATION_LABEL_MAX_CHARS,
    ERR_OUTLINE_CITATION_MISSING,
    settle_citations,
    source_ids,
    uncited_positions,
)
from rag_backend.domain.constants.ai_agents import ERR_INVALID_JSON
from rag_backend.domain.constants.prompt_packs import PromptCapability
from rag_backend.domain.life_insurance_claims import citation_holds
from rag_backend.domain.models.outline_revision import (
    OutlineRevision,
    OutlineRevisionRequest,
)
from rag_backend.domain.models.prompt_scope import PromptScope
from rag_backend.domain.slide_objects import VISUAL_KEY, object_choices
from rag_backend.infrastructure.llm.json_utils import extract_json

AGENT_OUTLINE_REVISION = "outline_revision"
_DOMAIN, _REVISE, _REPAIR, _VERSION = (
    "carousel_outline_revision",
    "revise",
    "repair",
    "v1",
)
_INDEX, _TITLE, _POINTS = "slide_index", "title", "key_points"
_SHOWN = (_INDEX, "role", _TITLE, _POINTS, CITATION_KEY)
_NO_TEXT = "-"


class _AgentState(Protocol):
    llm: BaseChatModel
    model_id: str


def _plan(slides: Iterable[dict[str, object]]) -> str:
    """The plan as the person saw it, without what only the code needs."""
    return "\n".join(
        json.dumps(
            {key: slide[key] for key in _SHOWN if key in slide}, ensure_ascii=False
        )
        for slide in slides
    )


def _data(text: str, tag: str) -> str:
    return delimited(sanitize_llm_input(text) or _NO_TEXT, tag)


def _style(scope: PromptScope) -> dict[str, object]:
    """The phrases and the drawings of a company's pack."""
    phrases = scope.voice.forbidden_phrases if scope.voice else ()
    return {
        "forbidden_phrases": phrases and _data("\n".join(phrases), "proibidas"),
        "objects": object_choices() if scope.draws_objects else (),
    }


def revision_prompt(request: OutlineRevisionRequest) -> str:
    """The whole prompt of one round."""
    earlier = "\n".join(f"- {note}" for note in request.earlier)
    persona = request.persona
    text, _model = render_prompt(
        _DOMAIN,
        _REVISE,
        {
            **_style(request.prompts),
            "slides": delimited(_plan(request.slides), "plano"),
            "wish": _data(request.wish, "pedido"),
            "earlier": earlier and _data(earlier, "pedidos_anteriores"),
            "topic": _data(request.topic, "tema"),
            "audience": _data(request.audience, "publico"),
            "brief": _data(request.brief, "briefing"),
            "thesis": request.thesis and _data(request.thesis, "tese"),
            "goal": request.goal and _data(request.goal, "acao_final"),
            "sources": delimited(
                "\n".join(map(sanitize_source, request.sources)) or _NO_TEXT,
                "fontes",
            ),
            "roles": request.roles,
            "known_sources": request.known_sources,
            "slide_count": len(request.slides),
            "policy_context": request.policy_context,
            "persona": pov_persona_context(persona) if persona else "",
        },
        version=_VERSION,
    )
    return with_team_notes(request.prompts, PromptCapability.OUTLINE, text)


def _change(raw: dict[str, object]) -> dict[str, object]:
    """The fields of one answered slide a person can ask to change; none if empty."""
    title, points = raw.get(_TITLE), raw.get(_POINTS)
    change: dict[str, object] = {}
    if isinstance(title, str) and title.strip():
        change[_TITLE] = title.strip()
    if isinstance(points, list):
        texts = [each.strip() for each in points if isinstance(each, str)]
        change[_POINTS] = [text for text in texts if text]
    for key in (CITATION_KEY, VISUAL_KEY):
        if isinstance(raw.get(key), dict):
            change[key] = raw[key]
    return change if change.get(_POINTS) or change.get(_TITLE) else {}


def _merged(
    slides: list[dict[str, object]], raw_changes: list[object]
) -> tuple[list[dict[str, object]], tuple[int, ...]]:
    """The plan with the answered slides in it, and which ones differ."""
    after = [dict(slide) for slide in slides]
    for raw in raw_changes:
        position = raw.get(_INDEX) if isinstance(raw, dict) else None
        if isinstance(position, int) and 1 <= position <= len(after):
            after[position - 1].update(_change(raw))
    changed = tuple(
        position
        for position, (old, new) in enumerate(zip(slides, after, strict=True), 1)
        if old != new
    )
    return after, changed


def _with_sources(
    request: OutlineRevisionRequest, slides: list[dict[str, object]]
) -> list[dict[str, object]]:
    texts = request.checked_sources
    if not texts:
        return slides
    ids = source_ids(len(texts))
    return settle_citations(slides, dict(zip(ids, texts, strict=True)), citation_holds)


def _refusal(request: OutlineRevisionRequest, missing: list[int]) -> AnswerRefusedError:
    text, _model = render_prompt(
        _DOMAIN,
        _REPAIR,
        {
            "slides": missing,
            "known_sources": request.known_sources,
            "label_max_chars": CITATION_LABEL_MAX_CHARS,
        },
        version=_VERSION,
    )
    return AnswerRefusedError(ERR_OUTLINE_CITATION_MISSING, text.strip())


def parse_revision(request: OutlineRevisionRequest, raw: str) -> OutlineRevision:
    """The plan after the round; refuses a changed rule without a usable source."""
    try:
        data = extract_json(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(ERR_INVALID_JSON) from exc
    changes = data.get("changes") if isinstance(data, dict) else None
    if not isinstance(data, dict) or not isinstance(changes, list):
        raise TypeError(ERR_INVALID_JSON)
    merged, changed = _merged(request.slides, changes)
    settled = _with_sources(request, merged)
    after = [
        settled[position - 1] if position in changed else slide
        for position, slide in enumerate(request.slides, 1)
    ]
    if request.known_sources:
        uncited = uncited_positions(after, request.roles, request.known_sources)
        missing = [position for position in uncited if position in changed]
        if missing:
            raise _refusal(request, missing)
    said = data.get("said")
    return OutlineRevision(
        slides=after,
        changed=changed,
        said=sanitize_llm_input(said) if isinstance(said, str) else "",
        refused=data.get("refused") is True,
    )


class OutlineRevisionMixin:
    """The revision call; needs ``llm`` and ``model_id``."""

    async def revise_outline(
        self: _AgentState, request: OutlineRevisionRequest
    ) -> OutlineRevision:
        """Change the plan the way the person asked, never answering from a cache."""
        parse: Callable[[str], OutlineRevision] = partial(parse_revision, request)
        revision, _raw = await ainvoke_json(
            self.llm,
            revision_prompt(request),
            JsonRetryPolicy(
                parse=parse, agent=AGENT_OUTLINE_REVISION, model_id=self.model_id
            ),
        )
        return revision


__all__ = ["OutlineRevisionMixin", "parse_revision", "revision_prompt"]
