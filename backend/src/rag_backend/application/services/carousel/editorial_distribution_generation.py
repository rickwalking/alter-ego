"""Caption and translation generation for editorial distribution."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar, cast

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage

from rag_backend.application.services.carousel.copy_budget_limits import (
    LimitScope,
    limits_payload,
    role_at,
)
from rag_backend.application.services.carousel.editorial_distribution_constants import (
    CAPTION_FALLBACK_HEADINGS_PLACEHOLDER,
    ERR_EN_TRANSLATION_PARSE_FAILED,
    JSON_SLIDE_NUMBER_ALIAS_KEY,
    JSON_SLIDES_EN_KEY,
    LONG_FORM_NOTES_KEY,
    OUTLINE_LEGACY_BODY_KEY,
    OUTLINE_LEGACY_HEADING_KEY,
    SLIDE_INDEX_KEY,
)
from rag_backend.application.services.carousel.editorial_distribution_slide import (
    _slide_body,
    _slide_heading,
    _slide_long_form_notes,
)
from rag_backend.application.services.carousel.editorial_translation_structure import (
    structured_source,
    structured_translation,
)
from rag_backend.application.services.carousel.json_answers import JsonAnswers
from rag_backend.application.services.carousel.localized_slide_builder import (
    resolve_policy_version,
    resolve_slide_type,
)
from rag_backend.application.services.carousel.owner_autofix_paths import map_texts
from rag_backend.application.services.carousel.owner_autofix_text import (
    normalize_emphasis,
)
from rag_backend.application.services.carousel.presentation_policy import (
    load_presentation_policy,
    render_pack_rubric,
)
from rag_backend.application.services.carousel.presentation_rubric import (
    RUBRIC_AUDIENCE_TRANSLATION,
)
from rag_backend.application.services.carousel.types import MAX_SLIDES
from rag_backend.application.services.carousel_template.prompts import (
    CaptionSource,
    build_slide_translation_prompt,
    caption_prompt,
)
from rag_backend.domain.constants.ai_agents import PROMPT_EDITORIAL_CAPTION_FALLBACK
from rag_backend.domain.constants.carousel import LANGUAGE_EN
from rag_backend.domain.constants.copy_budget_fit import TRANSLATION_LIMITS_KEY
from rag_backend.domain.constants.presentation_policy import (
    CREATE_TIME_PRESENTATION_POLICY_VERSION,
)
from rag_backend.domain.copy_sanitize import sanitize_model_copy
from rag_backend.domain.english_dates import clear_dates_in, text_of
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.prompt_scope import (
    LEGACY_SCOPE,
    PromptScope,
    RenderedPrompt,
)
from rag_backend.domain.models.team_notes import NO_NOTES, TeamNotes
from rag_backend.domain.prompt_trace import prompt_trace
from rag_backend.domain.run_work import WORK_TRANSLATING, RunWork, tell_work
from rag_backend.infrastructure.llm.json_utils import extract_json
from rag_backend.infrastructure.monitoring_langfuse import get_langfuse_runnable_config

T = TypeVar("T")


def _slide_headings_for_caption(
    slide_drafts: list[dict[str, object]],
) -> list[tuple[int, str]]:
    from rag_backend.application.services.carousel.editorial_distribution_constants import (
        DEFAULT_UNTITLED_SLIDE_LABEL,
    )

    headings: list[tuple[int, str]] = []
    for slide in slide_drafts[:MAX_SLIDES]:
        if not isinstance(slide, dict):
            continue
        index = int(slide.get(SLIDE_INDEX_KEY, len(headings) + 1))
        title = _slide_heading(slide)
        if title.strip() and title != DEFAULT_UNTITLED_SLIDE_LABEL:
            headings.append((index, sanitize_model_copy(title.strip())))
    return headings


def _slide_texts_for_caption(slide_drafts: list[dict[str, object]]) -> tuple[str, ...]:
    """What each slide says below its title: the text, then its points."""
    texts: list[str] = []
    for slide in slide_drafts[:MAX_SLIDES]:
        if not isinstance(slide, dict):
            continue
        parts = [_slide_body(slide)]
        for items in structured_source(slide).values():
            if isinstance(items, list):
                parts += [f"{item['title']}: {item['body']}" for item in items]
        text = "\n".join(part for part in parts if part.strip())
        if text:
            texts.append(sanitize_model_copy(text))
    return tuple(texts)


@dataclass(frozen=True)
class CaptionDrafts:
    """The slides a caption is about, and how the studio asked for the writing."""

    slides: list[dict[str, object]]
    notes: TeamNotes = NO_NOTES


async def _generate_caption(
    llm: BaseChatModel,
    project: CarouselProject,
    drafts: CaptionDrafts,
) -> str:
    slide_drafts = drafts.slides
    headings = _slide_headings_for_caption(slide_drafts)
    safe_title = sanitize_model_copy(project.title or project.topic)
    if headings:
        prompt = caption_prompt(
            project,
            CaptionSource(
                headings=headings,
                texts=_slide_texts_for_caption(slide_drafts),
                notes=drafts.notes,
            ),
        )
    else:
        prompt = RenderedPrompt(
            PROMPT_EDITORIAL_CAPTION_FALLBACK.format(
                title=safe_title,
                headings=CAPTION_FALLBACK_HEADINGS_PLACEHOLDER,
            )
        )
    with prompt_trace(prompt.trace):
        response = await llm.ainvoke(
            [HumanMessage(content=prompt.text)],
            get_langfuse_runnable_config(),
        )
    return str(response.content).strip()


def _build_translation_payload(
    slide_drafts: list[dict[str, object]],
) -> list[dict[str, object]]:
    """Build the list of slides to send for EN translation.

    The slide index falls back to the 1-based position like every other resolver. Copy
    is sent case- and markup-preserving: lowercased input came back as a fully lowercase
    EN slide with mangled tags. The PT long-form notes ship verbatim (model output
    already inside the pipeline; user inputs were sanitized at intake) so the EN blog
    gets translated prose. The TL;DR and item texts travel too, so EN keeps PT's shape,
    and PT emphasis travels as <strong> tags, the EN convention, so the keep-every-tag
    instruction yields EN emphasis instead of echoed PT markers. Each slide carries
    its field limits, from the contract values the validator enforces on its slide
    type, so the English copy is written to fit them.
    """
    payload: list[dict[str, object]] = []
    policy = load_presentation_policy(resolve_policy_version(slide_drafts))
    for slide in slide_drafts[:MAX_SLIDES]:
        if not isinstance(slide, dict):
            continue
        index = int(slide.get(SLIDE_INDEX_KEY, len(payload) + 1))
        item: dict[str, object] = {
            SLIDE_INDEX_KEY: index,
            OUTLINE_LEGACY_HEADING_KEY: sanitize_model_copy(_slide_heading(slide)),
            OUTLINE_LEGACY_BODY_KEY: sanitize_model_copy(_slide_body(slide)),
        }
        notes = _slide_long_form_notes(slide)
        if notes:
            item[LONG_FORM_NOTES_KEY] = notes
        item.update(structured_source(slide))
        translated = map_texts(item, lambda text: normalize_emphasis(LANGUAGE_EN, text))
        scope = LimitScope(
            resolve_slide_type(slide, index), role_at(policy, index), LANGUAGE_EN
        )
        translated[TRANSLATION_LIMITS_KEY] = limits_payload(scope, policy)
        payload.append(translated)
    return payload


def _parse_translation_response(
    data: dict[str, object],
) -> dict[int, dict[str, object]]:
    """Parse the LLM translation response into indexed translations."""
    raw_en = data.get(JSON_SLIDES_EN_KEY, [])
    if not isinstance(raw_en, list):
        raise TypeError(ERR_EN_TRANSLATION_PARSE_FAILED)
    result: dict[int, dict[str, object]] = {}
    for item in raw_en:
        if not isinstance(item, dict):
            continue
        index = item.get(SLIDE_INDEX_KEY, item.get(JSON_SLIDE_NUMBER_ALIAS_KEY))
        if not isinstance(index, int):
            continue
        translation: dict[str, object] = {
            OUTLINE_LEGACY_HEADING_KEY: str(item.get(OUTLINE_LEGACY_HEADING_KEY, "")),
            OUTLINE_LEGACY_BODY_KEY: str(item.get(OUTLINE_LEGACY_BODY_KEY, "")),
        }
        en_notes = item.get(LONG_FORM_NOTES_KEY)
        if isinstance(en_notes, str) and en_notes.strip():
            translation[LONG_FORM_NOTES_KEY] = en_notes.strip()
        translation.update(structured_source(item))
        result[index] = translation
    return result


def _with_pt_structure(
    translations: dict[int, dict[str, object]],
    slide_drafts: list[dict[str, object]],
) -> dict[int, dict[str, object]]:
    """Every translated slide carries its PT draft's structured extras."""
    for position, slide in enumerate(slide_drafts[:MAX_SLIDES]):
        if not isinstance(slide, dict):
            continue
        index = int(slide.get(SLIDE_INDEX_KEY, position + 1))
        translation = translations.get(index)
        if translation is not None:
            translation.update(structured_translation(slide, translation))
    return translations


@dataclass(frozen=True)
class _SingleCall:
    """One traced call, no retry: only when no retrying caller is injected."""

    llm: BaseChatModel

    async def __call__(self, prompt: str, parse: Callable[[str], T]) -> T:
        response = await self.llm.ainvoke(
            [HumanMessage(content=prompt)],
            get_langfuse_runnable_config(),
        )
        return parse(str(response.content))


@dataclass(frozen=True)
class TranslationOptions:
    """How to ask for the translation, and the prompts of the project."""

    answers: JsonAnswers | None = None
    prompts: PromptScope = LEGACY_SCOPE


_LEGACY_TRANSLATION = TranslationOptions()


async def _generate_en_translations(
    llm: BaseChatModel,
    slide_drafts: list[dict[str, object]],
    options: TranslationOptions = _LEGACY_TRANSLATION,
) -> dict[int, dict[str, object]]:
    """Translate the PT slides to EN with the versioned prompt.

    The prompt is the versioned YAML one carrying the contract's quality rubric.
    ``options.answers`` is the orchestrator's retrying caller (re-roll, repair, then the
    fallback model); without it the translation is one plain call on ``llm``.
    """
    payload = _build_translation_payload(slide_drafts)
    if not payload:
        return {}
    prompt = build_slide_translation_prompt(
        options.prompts,
        json.dumps(payload, ensure_ascii=False),
        render_pack_rubric(
            load_presentation_policy(CREATE_TIME_PRESENTATION_POLICY_VERSION),
            RUBRIC_AUDIENCE_TRANSLATION,
            options.prompts.pack,
        ),
    )
    ask = options.answers or _SingleCall(llm)
    await tell_work(RunWork(WORK_TRANSLATING))
    try:
        with prompt_trace(prompt.trace):
            translations = await ask(prompt.text, _parse_translation_answer)
    except TypeError as exc:
        raise ValueError(ERR_EN_TRANSLATION_PARSE_FAILED) from exc
    return _with_clear_dates(_with_pt_structure(translations, slide_drafts), payload)


def _with_clear_dates(
    translations: dict[int, dict[str, object]], payload: list[dict[str, object]]
) -> dict[int, dict[str, object]]:
    """Each date as one day for every reader, as the Portuguese slides give it."""
    own = {item[SLIDE_INDEX_KEY]: text_of(item) for item in payload}
    deck = "\n".join(own.values())
    return {
        index: {
            key: clear_dates_in(value, own.get(index, ""), deck)
            for key, value in translation.items()
        }
        for index, translation in translations.items()
    }


def _parse_translation_answer(raw: str) -> dict[int, dict[str, object]]:
    """Parse one translation answer; a malformed one raises for the retry policy.

    Unparsable JSON is a ``ValueError`` and a wrong shape a ``TypeError``, both
    ``en_translation_parse_failed``, so the shared JSON retry policy re-rolls,
    repairs and then re-issues the call on the fallback model first.
    """
    try:
        data = extract_json(raw)
    except (json.JSONDecodeError, TypeError) as exc:
        raise ValueError(ERR_EN_TRANSLATION_PARSE_FAILED) from exc
    if not isinstance(data, dict):
        raise TypeError(ERR_EN_TRANSLATION_PARSE_FAILED)
    return _parse_translation_response(cast(dict[str, object], data))


__all__ = [
    "TranslationOptions",
    "_generate_caption",
    "_generate_en_translations",
]
