"""``CoverEye`` on the configured fast chat model, which also takes pictures.

No model, provider or key of its own: production's fast model and its fallback both
see. One of the pictures is a sign with a random number. A model that cannot read it
back did not see the others either, whatever it says, and its answer is dropped.
"""

from __future__ import annotations

import asyncio
import base64
import secrets
from collections.abc import Sequence
from dataclasses import dataclass, field
from io import BytesIO
from typing import Annotated

import structlog
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from PIL import Image, ImageDraw, ImageFont, ImageOps
from pydantic import Field, OnErrorOmit, TypeAdapter, ValidationError

from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.agents.prompts.delimiting import delimited
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.domain.constants.langfuse_tracing import (
    TRACE_CONTENT_TYPE_CAROUSEL,
    TRACE_FIELD_AGENT_NAME,
    TRACE_FIELD_CONTENT_TYPE,
    TRACE_FIELD_PHASE,
    TRACE_FIELD_PROJECT_ID,
    TRACE_FIELD_USER_ID,
)
from rag_backend.modules.autopilot.domain.found_cover import (
    CoverSubject,
    KeywordSet,
    Link,
    Look,
    Medium,
    People,
    PhotoSeen,
)
from rag_backend.modules.autopilot.found_cover_constants import (
    KEYWORD_MAX_CHARS,
    KEYWORD_MIN_CHARS,
    KEYWORD_SETS_MAX,
    LOG_BLIND,
    LOG_FOUND_COVER,
    LOG_MODEL_FAILED,
)

logger = structlog.get_logger(__name__)

_DOMAIN, _VERSION = "found_cover", "v1"
_KEYWORDS, _JUDGE = "keywords", "judge"
_TRACE_PHASE, _TRACE_AGENT = "found_cover", "cover_finder"
_MODEL_SECONDS = 60.0
_FRAME = (400, 500)
_SIGN_SIZE = 150
_PICTURE_QUALITY = 80
_ABOUT_MAX_CHARS = 500
_WHITE, _BLACK = "#ffffff", "#000000"
_Part = str | dict[str, object]


_Words = Annotated[
    str, Field(min_length=KEYWORD_MIN_CHARS, max_length=KEYWORD_MAX_CHARS)
]


@dataclass(frozen=True)
class _Search:
    pt: _Words
    en: _Words


@dataclass(frozen=True)
class _Searches:
    searches: list[OnErrorOmit[_Search]]


@dataclass(frozen=True)
class _Seen:
    n: int
    shows: str
    medium: Medium
    people: People
    faces: int
    link: Link
    cover: int
    who: str = ""
    others: list[str] = field(default_factory=list)
    problem: str = ""


@dataclass(frozen=True)
class _Answer:
    sign: str | int
    pictures: list[OnErrorOmit[_Seen]]


_SEARCHES, _ANSWER = TypeAdapter(_Searches), TypeAdapter(_Answer)


class ModelCoverEye:
    """Two questions: what to search, and what is on the photos."""

    def __init__(self, model: BaseChatModel) -> None:
        self._model = model

    async def searches(self, subject: CoverSubject) -> tuple[KeywordSet, ...]:
        """Its own searches for the subject; none when it fails."""
        prompt, settings = render_prompt(
            _DOMAIN,
            _KEYWORDS,
            {"topic": _topic(subject), "sets": KEYWORD_SETS_MAX},
            version=_VERSION,
        )
        answer = await self._ask(subject, [prompt], settings)
        try:
            found = _SEARCHES.validate_json(_object(answer))
        except ValidationError:
            return ()
        sets = [KeywordSet(pt=each.pt, en=each.en) for each in found.searches]
        return tuple(sets[:KEYWORD_SETS_MAX])

    async def looks(
        self, subject: CoverSubject, photos: Sequence[PhotoSeen]
    ) -> tuple[Look, ...]:
        """What it sees on each photo; none when it fails or cannot see."""
        sign = f"{secrets.randbelow(9000) + 1000}"
        at = secrets.randbelow(len(photos) + 1)
        framed = await asyncio.to_thread(_framed, photos)
        framed.insert(at, _sign(sign))
        about = [_about(photo) for photo in photos]
        about.insert(at, "the sign")
        prompt, settings = render_prompt(
            _DOMAIN,
            _JUDGE,
            {
                "topic": _topic(subject),
                "total": len(framed),
                "pictures": _data(
                    "\n".join(f"{n}. {said}" for n, said in enumerate(about, 1)),
                    "pictures",
                ),
            },
            version=_VERSION,
        )
        parts: list[_Part] = [prompt]
        for number, content in enumerate(framed, 1):
            parts += [f"Picture {number}:", _picture(content)]
        answer = await self._ask(subject, parts, settings)
        found = _looks(answer, sign, at)
        return tuple(each for each in found if 1 <= each.number <= len(photos))

    async def _ask(
        self, subject: CoverSubject, parts: list[_Part], settings: dict[str, object]
    ) -> str:
        """What the model says in its time; empty when it fails."""
        from rag_backend.infrastructure.monitoring_langfuse import (
            get_langfuse_runnable_config,
            propagate_attributes,
        )

        content = [
            {"type": "text", "text": part} if isinstance(part, str) else part
            for part in parts
        ]
        trace = {
            TRACE_FIELD_PROJECT_ID: subject.topic_id,
            TRACE_FIELD_PHASE: _TRACE_PHASE,
            TRACE_FIELD_AGENT_NAME: _TRACE_AGENT,
            TRACE_FIELD_USER_ID: subject.owner_id,
            TRACE_FIELD_CONTENT_TYPE: TRACE_CONTENT_TYPE_CAROUSEL,
        }
        try:
            with propagate_attributes(metadata=trace):
                call = self._model.bind(**settings).ainvoke(
                    [HumanMessage(content=[*content])], get_langfuse_runnable_config()
                )
                message = await asyncio.wait_for(call, _MODEL_SECONDS)
        except Exception as exc:
            logger.warning(
                LOG_FOUND_COVER,
                outcome=LOG_MODEL_FAILED,
                topic_id=subject.topic_id,
                error=type(exc).__name__,
            )
            return ""
        return str(message.content).strip()


def _object(answer: str) -> str:
    """The JSON object of an answer, without a code fence or words around it."""
    return answer[answer.find("{") : answer.rfind("}") + 1]


def _data(value: str, tag: str) -> str:
    return delimited(sanitize_llm_input(value), tag)


def _topic(subject: CoverSubject) -> str:
    return _data(subject.words, "news")


def _about(photo: PhotoSeen) -> str:
    return " ".join(photo.about.split())[:_ABOUT_MAX_CHARS]


def _picture(content: bytes) -> dict[str, object]:
    address = f"data:image/jpeg;base64,{base64.b64encode(content).decode()}"
    return {"type": "image_url", "image_url": {"url": address}}


def _framed(photos: Sequence[PhotoSeen]) -> list[bytes]:
    """The photos cut as slide 1 will cut them, so the model judges the cover itself."""
    framed: list[bytes] = []
    for photo in photos:
        with Image.open(BytesIO(photo.small)) as opened:
            framed.append(_jpeg(ImageOps.fit(opened.convert("RGB"), _FRAME)))
    return framed


def _sign(number: str) -> bytes:
    image = Image.new("RGB", _FRAME, _WHITE)
    middle = (_FRAME[0] // 2, _FRAME[1] // 2)
    font = ImageFont.load_default(_SIGN_SIZE)
    ImageDraw.Draw(image).text(middle, number, _BLACK, font, "mm")
    return _jpeg(image)


def _jpeg(image: Image.Image) -> bytes:
    written = BytesIO()
    image.save(written, "JPEG", quality=_PICTURE_QUALITY)
    return written.getvalue()


def _looks(answer: str, sign: str, at: int) -> tuple[Look, ...]:
    """The looks, numbered as the photos were given; none without the right sign."""
    try:
        said = _ANSWER.validate_json(_object(answer))
    except ValidationError:
        return ()
    if str(said.sign).strip() != sign:
        logger.warning(LOG_FOUND_COVER, outcome=LOG_BLIND)
        return ()
    return tuple(
        Look(
            number=each.n if each.n <= at else each.n - 1,
            shows=each.shows,
            medium=each.medium,
            people=each.people,
            faces=each.faces,
            link=each.link,
            cover=each.cover,
            who=each.who,
            others=tuple(each.others),
            problem=each.problem,
        )
        for each in said.pictures
        if each.n != at + 1
    )


__all__ = ["ModelCoverEye"]
