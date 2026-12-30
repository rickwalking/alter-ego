"""Which text of a slide the persona judge scores, and when its last score still holds.

Prod carousel 2fe43d2c: the judge scored ``draft_text`` alone, the PT body a
reviewer edit mirrors, so a checklist slide was judged on a bare heading-less
line (slide 8 scored 15 on unchanged copy), and every content run re-judged every
slide at sampling temperature, so one revise of slide 9 moved slide 1 from 90 to
38. The judge now reads the slide's visible PT copy (heading, body, checklist
items and the TL;DR strip), and a slide whose copy did not change keeps its last
score: each stored entry carries the fingerprint of the text it judged.

Only the PT copy is judged and fingerprinted (the voice gate is about the owner's
Portuguese; the EN copy is a translation of it). Stats (numbers and labels) and
insight quotes (someone else's words) are left out on purpose. The fingerprint is
the real stabiliser: the judge also runs at temperature 0, which some reasoning
models ignore.

The last slide draws its closing sentence and the texts added to it, never its title or
its text, so only those are its voice. With neither, it has nothing to judge.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import partial

from rag_backend.application.services.carousel.bounded_gather import gather_bounded
from rag_backend.application.services.carousel.persona_judge import (
    VoiceJudge,
    judge_voice,
)
from rag_backend.domain.closing_line import CLOSING_LINE_KEY
from rag_backend.domain.constants.carousel import SLIDE_TYPE_CTA
from rag_backend.domain.constants.carousel_workflow import SLIDE_DRAFT_TEXT_KEY
from rag_backend.domain.constants.persona import PERSON_TEXT_KEY
from rag_backend.domain.constants.slide_fix import (
    PERSONA_SCORE_RESCORE_PENDING_KEY,
    PERSONA_SCORE_SLIDE_KEY,
)
from rag_backend.domain.constants.workflow_state_fields import STATE_FIELD_SLIDE_TYPE
from rag_backend.domain.persona_score import on_hundred_scale_entry, stored_overall
from rag_backend.domain.run_work import WORK_VOICE, WorkCount
from rag_backend.domain.slide_additions import ADDED_KEY

VOICE_TEXT_FINGERPRINT_KEY = "text_sha256"
_PRESENTATION_PT_KEY = "presentation_pt"
_HEADING_KEY = "heading"
_BODY_KEY = "body"
_TITLE_KEY = "title"
_ITEM_LIST_KEYS = ("features", "summary_points", "actions", ADDED_KEY)
_TLDR_KEY = "tldr_strip"
_ITEM_SEPARATOR = ": "
_LINE_SEPARATOR = "\n"
_FINGERPRINT_LENGTH = 16
_WORD = re.compile(r"\w+")


def _text(source: Mapping[str, object], key: str) -> str:
    value = source.get(key)
    return value.strip() if isinstance(value, str) else ""


def _item_lines(
    source: Mapping[str, object], list_keys: Sequence[str] = _ITEM_LIST_KEYS
) -> list[str]:
    lines: list[str] = []
    for list_key in list_keys:
        items = source.get(list_key)
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, Mapping):
                continue
            parts = [_text(item, _TITLE_KEY), _text(item, _BODY_KEY)]
            line = _ITEM_SEPARATOR.join(part for part in parts if part)
            if line:
                lines.append(line)
    return lines


def _is_last(draft: Mapping[str, object]) -> bool:
    return draft.get(STATE_FIELD_SLIDE_TYPE) == SLIDE_TYPE_CTA


def has_no_voice(draft: Mapping[str, object]) -> bool:
    """Whether the slide draws no words written for it: a last slide left as made."""
    return _is_last(draft) and not voice_text(draft)


def voice_text(draft: Mapping[str, object]) -> str:
    """The slide's visible PT copy: heading, body, every checklist item, TL;DR.

    The PT presentation payload wins (what the slide renders and the reviewer
    edits); a draft without one falls back to its title and ``draft_text``.
    """
    presentation = draft.get(_PRESENTATION_PT_KEY)
    source = presentation if isinstance(presentation, Mapping) else draft
    closing = _text(source, CLOSING_LINE_KEY)
    if _is_last(draft):
        added = _item_lines(source, (ADDED_KEY,))
        return _LINE_SEPARATOR.join(line for line in (*added, closing) if line)
    heading = _text(source, _HEADING_KEY) or _text(draft, _TITLE_KEY)
    body = _text(source, _BODY_KEY) or _text(draft, SLIDE_DRAFT_TEXT_KEY)
    lines = [heading, body, *_item_lines(source), _text(source, _TLDR_KEY)]
    lines.append(closing)
    return _LINE_SEPARATOR.join(line for line in lines if line)


def text_fingerprint(text: str) -> str:
    """A short, stable fingerprint of the judged text."""
    return hashlib.sha256(text.encode()).hexdigest()[:_FINGERPRINT_LENGTH]


def spoken_words(text: str) -> list[str]:
    """The words of ``text``: no bold, punctuation, spacing or capitals."""
    return _WORD.findall(text.casefold())


def person_mark(text: str) -> str:
    """The mark of a text a person wrote: the fingerprint of its words."""
    return text_fingerprint(" ".join(spoken_words(text)))


def says_person_text(entry: object, text: str) -> bool:
    """Whether ``text`` still has the words a person wrote, by its score entry."""
    mark = entry.get(PERSON_TEXT_KEY) if isinstance(entry, Mapping) else None
    return bool(mark) and mark == person_mark(text)


def _carried_mark(previous: object, item: _ToJudge) -> dict[str, object]:
    entry = previous.get(item.key) if isinstance(previous, Mapping) else None
    if not says_person_text(entry, item.text):
        return {}
    return {PERSON_TEXT_KEY: person_mark(item.text)}


def reusable_score(
    previous: object, key: str, fingerprint: str
) -> dict[str, object] | None:
    """The last score of ``key`` when it judged this exact text, else None.

    An entry without a fingerprint (scored before fingerprints existed), an
    unscored one, or one the autopilot marked for a re-score is judged again.
    """
    entry = previous.get(key) if isinstance(previous, Mapping) else None
    if not isinstance(entry, Mapping):
        return None
    still_valid = (
        entry.get(VOICE_TEXT_FINGERPRINT_KEY) == fingerprint
        and entry.get(PERSONA_SCORE_RESCORE_PENDING_KEY) is not True
        and stored_overall(entry) is not None
    )
    return dict(entry) if still_valid else None


def _stale_entry(previous: object, key: str) -> dict[str, object] | None:
    entry = previous.get(key) if isinstance(previous, Mapping) else None
    if not isinstance(entry, Mapping) or stored_overall(entry) is None:
        return None
    kept = {name: value for name, value in entry.items() if name != PERSON_TEXT_KEY}
    return {**kept, PERSONA_SCORE_RESCORE_PENDING_KEY: True}


@dataclass(frozen=True)
class SlideVoiceScoring:
    """The drafts to score, the judges, and the scores the state already holds."""

    slide_drafts: list[object]
    judge: VoiceJudge
    fallback: VoiceJudge | None
    previous: object
    concurrency: int


@dataclass(frozen=True)
class _ToJudge:
    key: str
    text: str
    fingerprint: str


async def score_slide_voices(command: SlideVoiceScoring) -> dict[str, object]:
    """``slide_N`` scores in slide order; only slides whose copy changed are judged.

    Judged slides run concurrently (bounded). Every judged entry stores the
    fingerprint of its text. When the judge gives no score, the slide keeps its
    previous entry marked ``rescore_pending`` (still gating on its last score, so a
    judge timeout never opens the gate); a slide with no previous entry stays
    unscored, as before. The mark of a person's text stays while its words do.
    """
    kept: dict[int, dict[str, object]] = {}
    pending: dict[int, _ToJudge] = {}
    for index, slide in enumerate(command.slide_drafts):
        text = voice_text(slide) if isinstance(slide, Mapping) else ""
        if not text:
            continue
        key = PERSONA_SCORE_SLIDE_KEY.format(index=index + 1)
        fingerprint = text_fingerprint(text)
        reused = reusable_score(command.previous, key, fingerprint)
        if reused is not None:
            kept[index] = reused
            continue
        pending[index] = _ToJudge(key, text, fingerprint)
    count = WorkCount(WORK_VOICE, len(pending))
    await count.begin()
    results = await gather_bounded(
        [
            partial(
                count.after,
                partial(judge_voice, command.judge, item.text, command.fallback),
            )
            for item in pending.values()
        ],
        command.concurrency,
    )
    for (index, item), result in zip(pending.items(), results, strict=True):
        mark = _carried_mark(command.previous, item)
        if result is not None:
            kept[index] = {
                **on_hundred_scale_entry(result),
                VOICE_TEXT_FINGERPRINT_KEY: item.fingerprint,
                **mark,
            }
            continue
        stale = _stale_entry(command.previous, item.key)
        if stale is not None or mark:
            kept[index] = {**(stale or {}), **mark}
    return {
        PERSONA_SCORE_SLIDE_KEY.format(index=index + 1): kept[index]
        for index in sorted(kept)
    }


__all__ = [
    "VOICE_TEXT_FINGERPRINT_KEY",
    "SlideVoiceScoring",
    "person_mark",
    "reusable_score",
    "says_person_text",
    "score_slide_voices",
    "spoken_words",
    "text_fingerprint",
    "voice_text",
]
