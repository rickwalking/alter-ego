"""The designer reads which pictures a person wants, and how."""

from __future__ import annotations

import json
from collections.abc import Collection

from langchain_core.language_models import BaseChatModel

from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.agents.llm_json_retry import JsonRetryPolicy, ainvoke_json
from rag_backend.agents.prompts.delimiting import delimited
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.domain.agent_words import whole_words
from rag_backend.domain.constants.ai_agents import ERR_INVALID_JSON
from rag_backend.domain.models.picture_wish import (
    MAX_PICTURE_WISH_CHARS,
    PictureWish,
    PictureWishToRead,
)
from rag_backend.infrastructure.llm.json_utils import extract_json

AGENT_PICTURE_WISH = "picture_wish_reader"
_DOMAIN, _NAME, _VERSION = "picture_wish", "read", "v3"
_NO_TEXT = "-"
_SLIDE_LINE = "{number}. {heading} | {scene} | {known}"
_MAX_SCENE_CHARS = 400
_SENTENCE_LINE = "[{number}] {sentence}"


def _data(text: str, tag: str) -> str:
    return delimited(sanitize_llm_input(text) or _NO_TEXT, tag)


def _variables(request: PictureWishToRead) -> dict[str, object]:
    slides = [
        _SLIDE_LINE.format(
            number=number,
            heading=heading or _NO_TEXT,
            scene=_text(request.scenes.get(number))[:_MAX_SCENE_CHARS] or _NO_TEXT,
            known=request.known.get(number) or _NO_TEXT,
        )
        for number, heading in sorted(request.slides.items())
    ]
    direction = [
        _SENTENCE_LINE.format(number=number, sentence=sentence)
        for number, sentence in enumerate(request.direction, 1)
    ]
    return {
        "slides": _data("\n".join(slides), "slides"),
        "direction": _data("\n".join(direction), "direction"),
        "chosen": ", ".join(map(str, sorted(request.chosen))),
        "wish": _data(request.wish, "wish"),
    }


def _clean(raw: object) -> str:
    return sanitize_llm_input(" ".join(raw.split()) if isinstance(raw, str) else "")


def _text(raw: object) -> str:
    return _clean(raw)[:MAX_PICTURE_WISH_CHARS]


def _numbers(raw: object, known: Collection[int]) -> frozenset[int]:
    if not isinstance(raw, list):
        return frozenset()
    return frozenset(
        each
        for each in raw
        if isinstance(each, int) and not isinstance(each, bool) and each in known
    )


def _entries(raw: object) -> list[dict[str, object]]:
    if raw is None:
        return []
    if not isinstance(raw, list) or not all(isinstance(each, dict) for each in raw):
        raise TypeError(ERR_INVALID_JSON)
    return raw


def _pictures(data: dict[str, object], known: Collection[int]) -> dict[int, str]:
    """Each named slide with its wish; the others too when all of them are meant."""
    pictures: dict[int, str] = {}
    for entry in _entries(data.get("pictures")):
        note = _text(entry.get("wish"))
        for number in _numbers([entry.get("slide")], known):
            if note:
                pictures[number] = note
    if others := _text(data.get("others")):
        pictures = {**dict.fromkeys(known, others), **pictures}
    kept = _numbers(data.get("keep"), known)
    return {number: note for number, note in pictures.items() if number not in kept}


def parse_picture_wish(raw: str, request: PictureWishToRead) -> PictureWish:
    """The answer of the model, limited to slides and sentences that exist."""
    try:
        data = extract_json(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(ERR_INVALID_JSON) from exc
    if not isinstance(data, dict):
        raise TypeError(ERR_INVALID_JSON)
    ids = range(1, len(request.direction) + 1)
    misplaced = {
        number - 1: slides
        for entry in _entries(data.get("misplaced"))
        for number in _numbers([entry.get("id")], ids)
        if (slides := _numbers(entry.get("slides"), request.slides))
    }
    return PictureWish(
        pictures=_pictures(data, request.slides),
        said=whole_words(_clean(data.get("said"))),
        misplaced=misplaced,
    )


async def read_picture_wish(
    llm: BaseChatModel, request: PictureWishToRead
) -> PictureWish:
    """Which pictures the person wants drawn again, each with its own wish."""
    prompt, _model = render_prompt(
        _DOMAIN, _NAME, _variables(request), version=_VERSION
    )
    policy = JsonRetryPolicy(
        parse=lambda raw: parse_picture_wish(raw, request),
        agent=AGENT_PICTURE_WISH,
        model_id=AGENT_PICTURE_WISH,
    )
    wish, _raw = await ainvoke_json(llm, prompt, policy)
    return wish


__all__ = ["AGENT_PICTURE_WISH", "parse_picture_wish", "read_picture_wish"]
