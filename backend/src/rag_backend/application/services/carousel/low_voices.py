"""More tries at the slides that do not sound like their persona.

The persona limit holds the review of a carousel, so a person would open one that is
held from the start. Each slide under the limit is said again before anybody reads it,
up to two times, with what the judge noted. The second try sees the first one and why it
did not do. New texts stay only when they score higher and keep the names and the
numbers. Only the modes whose pack has the prompt get the tries.
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, replace
from functools import partial
from typing import Protocol

import structlog

from rag_backend.application.services.carousel.bounded_gather import gather_bounded
from rag_backend.application.services.carousel.draft_blob_text import (
    parse_object_text,
)
from rag_backend.application.services.carousel.instruction_context_loader import (
    SlideLimitsRequest,
    slide_limits_text,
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
from rag_backend.domain.kept_facts import (
    NO_CHANGES,
    FactChanges,
    KnownFacts,
    changed_facts,
)
from rag_backend.domain.models.prompt_scope import PromptScope
from rag_backend.domain.models.spoken_slide import SpokenSlide
from rag_backend.domain.persona_score import stored_overall

logger = structlog.get_logger(__name__)

LOG_VOICE_TRIED = "carousel_low_voice_tried"
LOG_VOICE_FAILED = "carousel_low_voice_try_failed"
VOICE_TRIES = 2
_COVER = 1
_KEPT, _NOT_HIGHER = "kept", "not_higher"
_CHANGED_FACTS, _UNUSABLE = "changed_facts", "unusable"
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
    ``policy_version`` is the contract that says how long a text may be.
    """

    agent: Speaker
    prompts: PromptScope
    outline: object
    updates: Mapping[str, object]
    scorer: Scorer
    scope: frozenset[int] | None
    concurrency: int
    policy_version: str = ""


@dataclass(frozen=True)
class _Deck:
    """The drafts as they are now, and their scores."""

    drafts: list[object]
    scores: Mapping[str, object]


@dataclass(frozen=True)
class _Try:
    """One answer for a slide: its new draft, or why there is none."""

    draft: Draft | None = None
    outcome: str = _UNUSABLE
    text: str = ""
    changes: FactChanges = NO_CHANGES


@dataclass(frozen=True)
class _Asked:
    """A slide to say again, and its last try that did not do."""

    position: int
    last: _Try


def _key(position: int) -> str:
    return PERSONA_SCORE_SLIDE_KEY.format(index=position + 1)


def _is_low(command: LowVoices, deck: _Deck, position: int) -> bool:
    draft = deck.drafts[position]
    if not isinstance(draft, Mapping):
        return False
    index = resolve_slide_index(draft, position + 1)
    if command.scope is not None and index not in command.scope:
        return False
    entry = deck.scores.get(_key(position))
    if isinstance(entry, Mapping) and entry.get(PERSON_TEXT_KEY):
        return False
    score = stored_overall(entry)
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


def _notes(entry: object) -> tuple[str, ...]:
    raw = entry.get(KEY_VOICE_SUGGESTIONS) if isinstance(entry, Mapping) else None
    return tuple(str(each) for each in raw) if isinstance(raw, list) else ()


def _limits(command: LowVoices, index: int) -> str:
    """How long the texts of the slide may be: a longer one is shortened later."""
    if not command.policy_version or not isinstance(command.outline, list):
        return ""
    return slide_limits_text(
        SlideLimitsRequest(
            policy_version=command.policy_version,
            slide_number=index,
            slide_count=len(command.outline),
        )
    )


def _spoken(command: LowVoices, deck: _Deck, position: int) -> SpokenSlide:
    draft = _draft(deck, position)
    index = resolve_slide_index(draft, position + 1)
    plan = plan_of(command.outline, index)
    return SpokenSlide(
        title=str(draft.get(_TITLE) or "") or next(iter(plan), ""),
        facts=plan,
        texts_json=_texts(draft),
        limits=_limits(command, index),
        notes=_notes(deck.scores.get(_key(position))),
    )


def _draft(deck: _Deck, position: int) -> Draft:
    draft = deck.drafts[position]
    return dict(draft) if isinstance(draft, Mapping) else {}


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


def _with_answer(draft: Draft, answer: str, known: KnownFacts) -> _Try:
    """The draft with the answer, or why it cannot be used."""
    parsed = parse_object_text(answer) or {}
    body = _clean(parsed.get(_BODY))
    points = _said_points(draft, parsed.get(_POINTS))
    had_body = bool(str(draft.get(SLIDE_DRAFT_TEXT_KEY) or "").strip())
    if points is None or bool(body) != had_body:
        return _Try()
    said = {**draft, SLIDE_DRAFT_TEXT_KEY: body}
    if points:
        said[_SUMMARY_POINTS] = points
    changes = changed_facts(voice_text(draft), voice_text(said), known)
    if changes:
        return _Try(None, _CHANGED_FACTS, _texts(said), changes)
    return _Try(said, _NOT_HIGHER, _texts(said))


async def _said_again(command: LowVoices, deck: _Deck, slide: _Asked) -> _Try:
    """One try; a failure keeps the slide as it is."""
    spoken = _spoken(command, deck, slide.position)
    asked = replace(spoken, tried=slide.last.text, changes=slide.last.changes)
    try:
        answer = await command.agent.say_again(asked)
    except Exception as exc:
        error = type(exc).__name__
        logger.warning(LOG_VOICE_FAILED, slide=slide.position + 1, error=error)
        return _Try()
    known = KnownFacts(asked.facts, plan_of(command.outline, _COVER))
    return _with_answer(_draft(deck, slide.position), answer, known)


async def raise_low_voices(command: LowVoices) -> dict[str, object]:
    """The drafts and scores after the tries; empty when nothing got better."""
    raw = command.updates.get(STATE_FIELD_SLIDE_DRAFTS)
    scores = command.updates.get(STATE_FIELD_PERSONA_SCORES)
    if command.prompts.mode_pack != PROMPT_PACK_PERSONAL_V1:
        return {}
    if not isinstance(raw, list) or not isinstance(scores, Mapping):
        return {}
    first = deck = _Deck(list(raw), scores)
    tries: dict[int, _Try] = {}
    for _number in range(VOICE_TRIES):
        deck, tries = await _one_round(command, deck, tries)
    if deck is first:
        return {}
    return {
        STATE_FIELD_SLIDE_DRAFTS: deck.drafts,
        STATE_FIELD_PERSONA_SCORES: dict(deck.scores),
    }


async def _one_round(
    command: LowVoices, deck: _Deck, last: Mapping[int, _Try]
) -> tuple[_Deck, dict[int, _Try]]:
    """The deck after one try at each low slide, and the tries that did not do."""
    low = [at for at in range(len(deck.drafts)) if _is_low(command, deck, at)]
    asked = [_Asked(at, last.get(at, _Try())) for at in low]
    answers = await gather_bounded(
        [partial(_said_again, command, deck, each) for each in asked],
        command.concurrency,
    )
    tries = dict(zip(low, answers, strict=True))
    new = await _scores_of(command, deck, tries)
    kept = {at for at in low if tries[at].draft and _rose(deck.scores, new, at)}
    for at in low:
        _tell(at, _KEPT if at in kept else tries[at].outcome, (deck.scores, new))
    failed = {at: each for at, each in tries.items() if at not in kept}
    if not kept:
        return deck, failed
    drafts = [
        tries[at].draft if at in kept else each for at, each in enumerate(deck.drafts)
    ]
    raised = {_key(at): new[_key(at)] for at in kept}
    return _Deck(drafts, {**deck.scores, **raised}), failed


def _tell(
    position: int,
    outcome: str,
    scores: tuple[Mapping[str, object], Mapping[str, object]],
) -> None:
    """Log what a try gave, so a held slide can be explained later."""
    old, new = (stored_overall(each.get(_key(position))) for each in scores)
    logger.info(
        LOG_VOICE_TRIED, slide=position + 1, outcome=outcome, before=old, after=new
    )


async def _scores_of(
    command: LowVoices, deck: _Deck, tries: Mapping[int, _Try]
) -> Mapping[str, object]:
    """The scores with the new texts; empty when there is none to judge."""
    said = {at: each.draft for at, each in tries.items() if each.draft is not None}
    if not said:
        return {}
    drafts = [said.get(at, each) for at, each in enumerate(deck.drafts)]
    scored = await command.scorer(drafts, deck.scores)
    new = scored.get(STATE_FIELD_PERSONA_SCORES)
    return new if isinstance(new, Mapping) else {}


def _rose(old: Mapping[str, object], new: Mapping[str, object], position: int) -> bool:
    before, after = (stored_overall(each.get(_key(position))) for each in (old, new))
    return (after or 0.0) > (before or 0.0)


__all__ = ["VOICE_TRIES", "LowVoices", "raise_low_voices"]
