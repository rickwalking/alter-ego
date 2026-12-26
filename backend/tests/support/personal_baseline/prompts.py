"""The exact text each carousel step sends to the model, per content mode."""

from __future__ import annotations

import json
from typing import cast

from langchain_core.language_models import BaseChatModel

from rag_backend.agents.carousel_rubric_judge import CarouselRubricJudge
from rag_backend.agents.content_draft_agent import ContentDraftAgent
from rag_backend.agents.outline_agent import OutlineAgent
from rag_backend.agents.persona_agent import PersonaAgent
from rag_backend.agents.source_synthesis_agent import SourceSynthesisAgent
from rag_backend.application.services.carousel.content_mode_brief import (
    brief_for_project,
)
from rag_backend.application.services.carousel.editorial_distribution_generation import (
    CaptionDrafts,
    _generate_caption,
    _generate_en_translations,
)
from rag_backend.application.services.carousel.editorial_workflow_generators import (
    SlideDraftGenerationParams,
    generate_outline,
    generate_slide_drafts,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.outline_by_mode import (
    ModeOutlineRequest,
)
from rag_backend.application.services.carousel.research_synthesis import (
    synthesize_research,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.carousel_rubric import RubricJudgeRequest
from rag_backend.infrastructure.cache.ai_response_cache import get_ai_response_cache
from tests.support.personal_baseline.inputs import (
    MODES,
    SLIDE_COPY,
    SOURCES,
    personal_persona,
    personal_project,
    personal_rubric,
)
from tests.support.personal_baseline.recording_model import RecordingModel

_SAMPLE = "O modelo acertou. O processo não."


def _as_llm(model: RecordingModel) -> BaseChatModel:
    return cast(BaseChatModel, model)


def _outline_answer(slide_count: int) -> str:
    slides = [
        {"slide_index": n, "title": copy.pt[0], "key_points": [copy.pt[1] or "Seguir"]}
        for n, copy in enumerate(SLIDE_COPY[:slide_count], 1)
    ]
    return json.dumps(slides, ensure_ascii=False)


def _draft_answers(slide_count: int) -> list[str]:
    return [
        json.dumps(
            {"draft_text": f"{copy.pt[0]}\n{copy.pt[1]}", "long_form_notes": "Notas."},
            ensure_ascii=False,
        )
        for copy in SLIDE_COPY[:slide_count]
    ]


async def _outline(project: CarouselProject, slide_count: int) -> tuple[str, list]:
    hooks = json.dumps({"candidates": [{"text": SLIDE_COPY[0].pt[0]}]})
    model = RecordingModel([_outline_answer(slide_count), hooks])
    outline = await generate_outline(
        OutlineAgent(_as_llm(model)),
        ModeOutlineRequest(
            workflow_input=EditorialWorkflowStartInput(
                topic=project.topic,
                audience=project.audience,
                brief="Mostrar que o limite passou a ser a revisão.",
                sources=SOURCES,
                persona=personal_persona(),
            ),
            brief=brief_for_project(project),
            recent_hooks=("Seu agente mente para você",),
        ),
    )
    return model.text(), outline


async def _content(project: CarouselProject, outline: list) -> tuple[str, list]:
    model = RecordingModel(_draft_answers(len(outline)))
    drafts = await generate_slide_drafts(
        ContentDraftAgent(_as_llm(model)),
        SlideDraftGenerationParams(
            outline=outline,
            learned_examples=["Trocar 'alavancar' por 'usar'."],
            revision_notes=["Corte o adjetivo do slide 2."],
            mode=brief_for_project(project),
            concurrency=1,
            rubric=personal_rubric(),
        ),
    )
    return model.text(), drafts


async def _distribution(project: CarouselProject, drafts: list) -> dict[str, str]:
    caption = RecordingModel(["Legenda."])
    await _generate_caption(_as_llm(caption), project, CaptionDrafts(drafts))
    translation = RecordingModel(['{"slides_en": []}'])
    await _generate_en_translations(_as_llm(translation), drafts)
    return {"caption": caption.text(), "translation_en": translation.text()}


async def mode_prompts(mode: str) -> dict[str, str]:
    """Outline, hook, content, caption and translation prompts of one mode."""
    get_ai_response_cache().clear()
    project = personal_project(mode)
    slide_count = brief_for_project(project).policy.slide_count
    outline_text, outline = await _outline(project, slide_count)
    content_text, drafts = await _content(project, outline)
    steps = {
        "outline_and_hook": outline_text,
        "content": content_text,
        **await _distribution(project, drafts),
    }
    return {f"prompts/{mode}/{step}.txt": text for step, text in steps.items()}


async def shared_prompts() -> dict[str, str]:
    """Research, persona and rubric prompts, which do not depend on the mode."""
    get_ai_response_cache().clear()
    research = RecordingModel(['{"key_points": [], "summary": "s"}'])
    await synthesize_research(SourceSynthesisAgent(_as_llm(research)), SOURCES)
    persona = RecordingModel(["{}", _SAMPLE])
    agent = PersonaAgent(persona=personal_persona(), llm=_as_llm(persona))
    await agent.evaluate_match(_SAMPLE)
    await agent.enforce(_SAMPLE)
    rubric = RecordingModel(['{"criteria": [{"id": "clarity", "score": 90}]}'])
    await CarouselRubricJudge(_as_llm(rubric)).score(
        RubricJudgeRequest(rubric=personal_rubric(), content=_SAMPLE)
    )
    return {
        "prompts/shared/research.txt": research.text(),
        "prompts/shared/persona.txt": persona.text(),
        "prompts/shared/rubric.txt": rubric.text(),
    }


async def all_prompts() -> dict[str, str]:
    """Every rendered prompt golden, keyed by file name."""
    prompts = await shared_prompts()
    for mode in MODES:
        prompts.update(await mode_prompts(mode))
    return prompts


__all__ = ["all_prompts", "mode_prompts", "shared_prompts"]
