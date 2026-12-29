"""One more try at the slides that do not sound like their persona.

The persona limit holds the review of a carousel, so a person would open one that is
held from the start. Each slide under the limit is said again once, with what the judge
noted, before anybody reads it. The new texts stay only when they score higher and keep
the names and the numbers. Only the modes whose pack has the prompt get the try.
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from functools import partial
from typing import Protocol

import structlog

from rag_backend.application.services.carousel.bounded_gather import gather_bounded
from rag_backend.application.services.carousel.draft_blob_text import (
    parse_object_text,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    resolve_slide_index,
)
from rag_backend.application.services.carousel.persona_slide_scoring import voice_text
from rag_backend.application.services.carousel.slide_plan import plan_of
from rag_backend.domain.constants.carousel_workflow import SLIDE_DRAFT_TEXT_KEY
from rag_backend.domain.constants.persona import (
    KEY_VOICE_SUGGESTIONS,
    PERSON_TEXT_KEY,
    VOICE_MATCH_MIN_SCORE,
)
from rag_backend.domain.constants.prompt_packs import PROMPT_PACK_PERSONAL_V1
from rag_backend.domain.constants.slide_fix import PERSONA_SCORE_SLIDE_KEY
from rag_backend.domain.constants.workflow_state_fields import (
    STATE_FIELD_PERSONA_SCORES,
    STATE_FIELD_SLIDE_DRAFTS,
)
from rag_backend.domain.copy_sanitize import sanitize_model_copy
from rag_backend.domain.kept_facts import keeps_facts
from rag_backend.domain.models.prompt_scope import PromptScope
from rag_backend.domain.models.spoken_slide import SpokenSlide
from rag_backend.domain.persona_score import stored_overall

logger = structlog.get_logger(__name__)

LOG_VOICE_RAISED = "carousel_low_voices_said_again"
LOG_VOICE_FAILED = "carousel_low_voice_try_failed"
_BODY, _POINTS, _TITLE = "body", "points", "title"
_SUMMARY_POINTS = "summary_points"
_POINT_TEXTS = (_TITLE, _BODY)
_TITLE_END = ".;:, "
Draft = dict[str, object]
Scorer = Callable[[object, object], Awaitable[dict[str, object]]]


class Speaker(Protocol):
    """The persona's agent, as this step uses it."""

    async def say_again(self, slide: SpokenSlide) -> str:
        """The model's answer for one slide."""
        ...


@dataclass(frozen=True, kw_only=True)
class LowVoices:
    """The drafts and scores of a run, its plan, and who speaks and who judges.

    ``scope`` is the slides a revision may change; None is every slide.
    """

    agent: Speaker
    prompts: PromptScope
    outline: object
    updates: Mapping[str, object]
    scorer: Scorer
    scope: frozenset[int] | None
    concurrency: int


def _key(position: int) -> str:
    return PERSONA_SCORE_SLIDE_KEY.format(index=position + 1)


def _score(scores: object, position: int) -> float | None:
    entry = scores.get(_key(position)) if isinstance(scores, Mapping) else None
    return stored_overall(entry)


def _is_low(command: LowVoices, position: int, draft: object) -> bool:
    if not isinstance(draft, Mapping):
        return False
    index = resolve_slide_index(draft, position + 1)
    if command.scope is not None and index not in command.scope:
        return False
    scores = command.updates.get(STATE_FIELD_PERSONA_SCORES)
    entry = scores.get(_key(position)) if isinstance(scores, Mapping) else None
    if isinstance(entry, Mapping) and entry.get(PERSON_TEXT_KEY):
        return False
    score = _score(scores, position)
    return score is not None and score < VOICE_MATCH_MIN_SCORE


def _points(draft: Mapping[str, object]) -> list[Draft]:
    raw = draft.get(_SUMMARY_POINTS)
    given = raw if isinstance(raw, list) else []
    return [dict(each) for each in given if isinstance(each, Mapping)]


def _texts(draft: Mapping[str, object]) -> str:
    """The texts of the draft as the JSON the model answers with."""
    points = [
        {name: str(point.get(name) or "") for name in _POINT_TEXTS}
        for point in _points(draft)
    ]
    body = str(draft.get(SLIDE_DRAFT_TEXT_KEY) or "")
    return json.dumps({_BODY: body, _POINTS: points}, ensure_ascii=False)


def _spoken(command: LowVoices, position: int, draft: Draft) -> SpokenSlide:
    scores = command.updates.get(STATE_FIELD_PERSONA_SCORES)
    entry = scores.get(_key(position)) if isinstance(scores, Mapping) else None
    notes = entry.get(KEY_VOICE_SUGGESTIONS) if isinstance(entry, Mapping) else None
    plan = plan_of(command.outline, resolve_slide_index(draft, position + 1))
    title = str(draft.get(_TITLE) or "") or next(iter(plan), "")
    return SpokenSlide(
        title=title,
        facts=plan,
        texts_json=_texts(draft),
        notes=tuple(str(each) for each in notes) if isinstance(notes, list) else (),
    )


def _clean(value: object) -> str:
    return sanitize_model_copy(value).strip() if isinstance(value, str) else ""


def _said_points(draft: Draft, answered: object) -> list[Draft] | None:
    """The points with their new texts; None when they are not the same ones."""
    points = _points(draft)
    given = answered if isinstance(answered, list) else []
    if len(points) != len(given):
        return None
    said = [_said_point(*pair) for pair in zip(points, given, strict=True)]
    whole = [each for each in said if each is not None]
    return whole if len(whole) == len(points) else None


def _said_point(point: Draft, new: object) -> Draft | None:
    """The point with its new title and body; None when one of them is missing."""
    given = new if isinstance(new, dict) else {}
    texts = {name: _clean(given.get(name)) for name in _POINT_TEXTS}
    texts[_TITLE] = texts[_TITLE].rstrip(_TITLE_END)
    return {**point, **texts} if all(texts.values()) else None


def _with_answer(draft: Draft, answer: str, plan: tuple[str, ...]) -> Draft | None:
    """The draft with the answer; None when it cannot be used or changes a fact."""
    parsed = parse_object_text(answer) or {}
    body = _clean(parsed.get(_BODY))
    points = _said_points(draft, parsed.get(_POINTS))
    had_body = bool(str(draft.get(SLIDE_DRAFT_TEXT_KEY) or "").strip())
    if points is None or bool(body) != had_body:
        return None
    said = {**draft, SLIDE_DRAFT_TEXT_KEY: body}
    if points:
        said[_SUMMARY_POINTS] = points
    return said if keeps_facts(voice_text(draft), voice_text(said), plan) else None


async def _said_again(command: LowVoices, position: int, draft: Draft) -> Draft | None:
    """One try; a failure keeps the slide as it is."""
    slide = _spoken(command, position, draft)
    try:
        answer = await command.agent.say_again(slide)
    except Exception as exc:
        logger.warning(LOG_VOICE_FAILED, slide=position + 1, error=type(exc).__name__)
        return None
    return _with_answer(draft, answer, slide.facts)


async def raise_low_voices(command: LowVoices) -> dict[str, object]:
    """The drafts and scores after the try; empty when nothing got better."""
    raw = command.updates.get(STATE_FIELD_SLIDE_DRAFTS)
    drafts = list(raw) if isinstance(raw, list) else []
    if command.prompts.mode_pack != PROMPT_PACK_PERSONAL_V1:
        return {}
    low = [at for at, each in enumerate(drafts) if _is_low(command, at, each)]
    answers = await gather_bounded(
        [partial(_said_again, command, at, drafts[at]) for at in low],
        command.concurrency,
    )
    said = {at: new for at, new in zip(low, answers, strict=True) if new is not None}
    if not said:
        return {}
    return await _better(command, drafts, said)


async def _better(
    command: LowVoices, drafts: list[object], said: Mapping[int, Draft]
) -> dict[str, object]:
    """``drafts`` with the new texts that score higher than the old ones."""
    old = command.updates.get(STATE_FIELD_PERSONA_SCORES)
    tried = [said.get(at, each) for at, each in enumerate(drafts)]
    new = (await command.scorer(tried, old)).get(STATE_FIELD_PERSONA_SCORES)
    if not isinstance(old, Mapping) or not isinstance(new, Mapping):
        return {}
    kept = {
        at: each
        for at, each in said.items()
        if (_score(new, at) or 0.0) > (_score(old, at) or 0.0)
    }
    logger.info(LOG_VOICE_RAISED, tried=len(said), kept=len(kept))
    if not kept:
        return {}
    scores = {**old, **{_key(at): new[_key(at)] for at in kept}}
    return {
        STATE_FIELD_SLIDE_DRAFTS: [
            kept.get(at, each) for at, each in enumerate(drafts)
        ],
        STATE_FIELD_PERSONA_SCORES: scores,
    }


__all__ = ["LowVoices", "raise_low_voices"]
