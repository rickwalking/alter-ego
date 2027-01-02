"""The writer changes the texts it wrote after a person's feedback.

The model answers with the texts that change. Every other text stays where it is, so a
wish about one sentence cannot rewrite a slide, and never the whole carousel.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, replace

from langchain_core.language_models import BaseChatModel

from rag_backend.agents.input_sanitizer import sanitize_llm_input
from rag_backend.agents.llm_json_retry import (
    AnswerRefusedError,
    JsonRetryPolicy,
    ainvoke_json,
)
from rag_backend.agents.prompts.delimiting import delimited
from rag_backend.agents.prompts.registry import render_prompt
from rag_backend.agents.research_material import MaterialTags, material
from rag_backend.domain.constants.ai_agents import ERR_INVALID_JSON
from rag_backend.domain.copy_sanitize import sanitize_edited_copy
from rag_backend.domain.models.text_revision import (
    SlideText,
    TextRevision,
    TextRevisionRequest,
)
from rag_backend.domain.models.told_story import StoryToCheck
from rag_backend.infrastructure.llm.json_utils import extract_json

AGENT_TEXT_REVISION = "text_revision"
AGENT_STORY_CHECK = "story_check"
ERR_INCOMPLETE = "text_revision_incomplete"
_DOMAIN, _VERSION = "carousel_text_revision", "v4"
_CHECK_DOMAIN, _CHECK_VERSION = "carousel_story_check", "v3"
_NO_TEXT = "-"
_TAGS = MaterialTags(facts="fatos", page="pagina")
_Places = dict[tuple[int, str, str], SlideText]


def _data(text: str, tag: str) -> str:
    return delimited(sanitize_llm_input(text) or _NO_TEXT, tag)


def _slides(texts: tuple[SlideText, ...]) -> str:
    """One line per slide and language, each text with its limit."""
    lines: dict[tuple[int, str], dict[str, object]] = {}
    for each in texts:
        shown: dict[str, object] = {"text": each.text}
        if each.max_characters:
            shown["max"] = each.max_characters
        lines.setdefault((each.slide, each.language), {})[each.path] = shown
    return "\n".join(
        json.dumps(
            {"slide": slide, "language": language, "texts": own}, ensure_ascii=False
        )
        for (slide, language), own in lines.items()
    )


def text_revision_prompt(request: TextRevisionRequest) -> str:
    """The whole prompt of one round."""
    earlier = "\n".join(f"- {note}" for note in request.earlier)
    text, _model = render_prompt(
        _DOMAIN,
        "revise",
        {
            "slides": delimited(_slides(request.texts), "textos"),
            "wish": _data(request.wish, "pedido"),
            "earlier": earlier and _data(earlier, "pedidos_anteriores"),
            "topic": _data(request.topic, "tema"),
            **material(request.facts, request.pages, _TAGS),
            "own_story": request.own_story and _data(request.own_story, "historia"),
            "voice": request.voice and delimited(request.voice, "voz"),
            "open_slides": sorted(request.open_slides),
            "named": sorted(request.named),
            "unknown": request.unknown,
        },
        version=_VERSION,
    )
    return text


def story_check_prompt(story: StoryToCheck) -> str:
    """The whole prompt of one check."""
    text, _model = render_prompt(
        _CHECK_DOMAIN,
        "check",
        {
            "slides": delimited(_slides(story.texts), "textos"),
            "told": _data("\n\n".join(story.told), "contado"),
            **material(story.facts, story.pages, _TAGS),
            "voice": story.voice and delimited(story.voice, "autor"),
        },
        version=_CHECK_VERSION,
    )
    return text


def _changed(raw: object, texts: _Places) -> SlideText | None:
    """The answered text, when it is one of the carousel's and really different."""
    if not isinstance(raw, Mapping):
        return None
    slide, text = raw.get("slide"), raw.get("text")
    place = (slide, str(raw.get("language")), str(raw.get("field")))
    known = next((each for key, each in texts.items() if key == place), None)
    if known is None or not isinstance(text, str):
        return None
    cleaned = sanitize_edited_copy(text)
    if not cleaned or cleaned == known.text.strip():
        return None
    return replace(known, text=cleaned)


def _alone(changes: _Places, texts: _Places) -> list[str]:
    """The changed texts whose other language did not change."""
    return [
        f"slide {slide}, {language}, {path}"
        for slide, language, path in changes
        if any(
            (one, name) == (slide, path)
            and other != language
            and (one, other, name) not in changes
            for one, other, name in texts
        )
    ]


def _left_out(
    request: TextRevisionRequest, answer: Mapping[str, object], changes: _Places
) -> list[int]:
    """The named slides the answer neither changes nor mentions as left.

    An answer without any change speaks for all of them.
    """
    if not changes or answer.get("anew") is True:
        return []
    raw = answer.get("stayed")
    told = raw if isinstance(raw, list) else []
    changed = {slide for slide, _language, _path in changes}
    return sorted(
        each for each in request.named if each not in changed and each not in told
    )


def _refuse_incomplete(
    request: TextRevisionRequest, answer: Mapping[str, object], changes: _Places
) -> None:
    """Send back one language alone that is not meant, and slides left out."""
    texts = {each.place: each for each in request.texts}
    alone = [] if answer.get("one_language") is True else _alone(changes, texts)
    left_out = _left_out(request, answer, changes)
    if not alone and not left_out:
        return
    text, _model = render_prompt(
        _DOMAIN, "repair", {"places": alone, "left_out": left_out}, version=_VERSION
    )
    raise AnswerRefusedError(ERR_INCOMPLETE, text.strip())


def parse_text_revision(
    request: TextRevisionRequest, raw: str, *, strict: bool = True
) -> TextRevision:
    """The round's changes; a strict reading refuses an answer that is incomplete."""
    try:
        data = extract_json(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(ERR_INVALID_JSON) from exc
    answered = data.get("changes") if isinstance(data, dict) else None
    if not isinstance(data, dict) or not isinstance(answered, list):
        raise TypeError(ERR_INVALID_JSON)
    texts = {
        each.place: each for each in request.texts if each.slide in request.open_slides
    }
    found = (_changed(each, texts) for each in answered)
    changes = {each.place: each for each in found if each is not None}
    if strict:
        _refuse_incomplete(request, data, changes)
    said = data.get("said")
    return TextRevision(
        changes=tuple(changes.values()),
        said=sanitize_llm_input(said) if isinstance(said, str) else "",
        refused=data.get("refused") is True,
        anew=data.get("anew") is True,
    )


@dataclass(frozen=True)
class TextRevisionAgent:
    """Asks the model for the changes, never answering from a cache."""

    llm: BaseChatModel
    model_id: str = AGENT_TEXT_REVISION

    async def revise_texts(self, request: TextRevisionRequest) -> TextRevision:
        """Change the texts the way the person asked.

        An answer in one language only, or one that leaves out a named slide without
        saying so, is sent back once, then taken as it is.
        """
        return await self._answered(
            request, text_revision_prompt(request), AGENT_TEXT_REVISION
        )

    async def only_what_was_told(self, story: StoryToCheck) -> TextRevision:
        """Correct the texts that tell what neither the author nor the research did."""
        request = TextRevisionRequest(
            topic="",
            texts=story.texts,
            wish="",
            open_slides=frozenset(each.slide for each in story.texts),
        )
        return await self._answered(
            request, story_check_prompt(story), AGENT_STORY_CHECK
        )

    async def _answered(
        self, request: TextRevisionRequest, prompt: str, agent: str
    ) -> TextRevision:
        sent_back: list[str] = []

        def parse(raw: str) -> TextRevision:
            try:
                return parse_text_revision(request, raw, strict=not sent_back)
            except AnswerRefusedError as refused:
                sent_back.append(refused.repair)
                raise

        revision, _raw = await ainvoke_json(
            self.llm,
            prompt,
            JsonRetryPolicy(parse=parse, agent=agent, model_id=self.model_id),
        )
        return revision


__all__ = [
    "TextRevisionAgent",
    "parse_text_revision",
    "story_check_prompt",
    "text_revision_prompt",
]
