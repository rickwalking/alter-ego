"""Every prompt a personal carousel of an added mode sends, up to the caption.

Gherkin: tests/features/studio_modes_ae0784.feature
"""

from __future__ import annotations

import json
import re
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.agents.content_draft_agent import ContentDraftAgent
from rag_backend.agents.outline_agent import OutlineAgent
from rag_backend.application.services.carousel import phase_artifact_runner
from rag_backend.application.services.carousel.content_mode_brief import (
    brief_for_project,
)
from rag_backend.application.services.carousel.editorial_workflow_types import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.phase_artifact_runner import (
    PhaseArtifactRunner,
    PhaseArtifactRunnerConfig,
)
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
)
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.citations import ERR_SOURCES_REQUIRED
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.infrastructure import container
from rag_backend.infrastructure.cache.ai_response_cache import get_ai_response_cache
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from tests.unit.llm_fakes_ae0391 import FakeChat

_MODES = ("educational", "story", "curiosities")
_SAMPLE = "Conto as coisas devagar, como numa conversa de varanda."
_SOURCES = [{"content": "O relógio de água já existia no Egito antigo."}]
_BRIEF = "Meu avô consertava relógios na garagem"
_DRAFT = "long_form_notes é OBRIGATÓRIO"
_HOOK = "Escreva EXATAMENTE 5 candidatos"
_OUTLINE = "Planeje um carrossel do Instagram"
_CAPTION = "Escreva a legenda do Instagram deste carrossel"
_REWRITE = "CONTENT TO REWRITE"
_SCORE = "Avalie quanto o texto abaixo soa como a persona"
_AGAIN = "não soa como a pessoa que assina"
_SAID = "Repara, o Egito já media as horas."
_WRITERS = (_DRAFT, _HOOK, _OUTLINE, _CAPTION)
_TECH = re.compile(r"\bIA\b|programador|Copilot|Claude|GitHub|Radar IA", re.IGNORECASE)


class _Model:
    """Answers each step with what it parses, and keeps every prompt."""

    def __init__(self, slides: int) -> None:
        self.prompts: list[str] = []
        self._slides = slides
        self.flat = False

    def reply(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if _SCORE in prompt:
            return json.dumps({"overall": 82 if self.heard(prompt) else 40})
        if _AGAIN in prompt:
            return json.dumps({"body": _SAID, "points": []})
        if "slides_en" in prompt:
            return json.dumps({"slides_en": []})
        if _DRAFT in prompt:
            return json.dumps({
                "draft_text": "O relógio de água marcava as horas no Egito antigo.",
                "long_form_notes": "Notas do slide.",
            })
        if "candidates" in prompt:
            return json.dumps({"candidates": [{"text": "Quem mediu a primeira hora?"}]})
        if "key_points" in prompt:
            return json.dumps([
                {
                    "slide_index": number,
                    "title": f"O relógio mudou {number} vezes",
                    "key_points": ["Existia no Egito antigo"],
                    "citation": {"source_id": "S1", "label": "Museu do Relógio"},
                }
                for number in range(1, self._slides + 1)
            ])
        return "Um relógio de água marcava as horas."

    def heard(self, prompt: str) -> bool:
        return not self.flat or _SAID in prompt

    def of(self, step: str) -> list[str]:
        return [prompt for prompt in self.prompts if step in prompt]


async def _run(
    session: AsyncSession, mode: str, sources: list[dict[str, str]]
) -> tuple[PhaseArtifactRunner, _Model, CarouselWorkflowState]:
    get_ai_response_cache().clear()
    project = await PostgresCarouselRepository(session=session).create_project(
        CarouselProject(
            topic="A história do relógio",
            audience="Curiosos",
            niche=_BRIEF,
            content_mode=mode,
            presentation_policy_version=create_time_policy_version(mode),
        )
    )
    model = _Model(brief_for_project(project).policy.slide_count)
    llm = FakeChat(reply=model.reply)
    runner = PhaseArtifactRunner(
        PhaseArtifactRunnerConfig(
            outline_agent=OutlineAgent(llm),
            content_agent=ContentDraftAgent(llm),
            llm=llm,
            db=session,
            workflow_input=EditorialWorkflowStartInput(
                topic=project.topic,
                audience=project.audience,
                brief=_BRIEF,
                sources=sources,
                persona=PersonaProfile(
                    id=str(uuid4()), name="Lia", writing_samples=[_SAMPLE]
                ),
            ),
            gate_repair_tracing=dict,
            draft_concurrency=1,
            slide_draft_retry=AsyncMock(return_value=None),
        )
    )
    return runner, model, {"project_id": str(project.id), "current_phase": "outline"}


@pytest.fixture(autouse=True)
def _no_other_models(monkeypatch: pytest.MonkeyPatch) -> None:
    """The embeddings and the LinkedIn writer call providers of their own."""
    monkeypatch.setattr(phase_artifact_runner, "OpenAIEmbeddings", AsyncMock)
    linkedin = MagicMock(generate_both=AsyncMock(return_value=(None, None)))
    services = MagicMock(linkedin_post_generator=lambda: linkedin)
    monkeypatch.setattr(container, "get_container", lambda: services)


# Scenario: The added modes write with their own prompts
@pytest.mark.parametrize("mode", _MODES)
async def test_the_mode_and_the_persona_reach_the_prompts(
    db_session: AsyncSession, mode: str
) -> None:
    runner, model, state = await _run(db_session, mode, _SOURCES)
    state = {**state, **await runner.ensure_for_phase(state)}
    state = {**state, "current_phase": "content"}
    state = {**state, **await runner.ensure_for_phase(state)}
    assert len(state["localized_slides"]) == 8
    for step in _WRITERS:
        assert model.of(step), step
        assert {found for p in model.of(step) for found in _TECH.findall(p)} == set()
    assert any(_BRIEF in prompt for prompt in model.of(_OUTLINE))
    assert any(_SAMPLE in prompt for prompt in model.of(_REWRITE))
    assert model.of(_SCORE)


# Scenario: A slide without the voice is said again
@pytest.mark.parametrize("mode", _MODES)
async def test_a_flat_slide_is_said_again_before_the_review(
    db_session: AsyncSession, mode: str
) -> None:
    runner, model, state = await _run(db_session, mode, _SOURCES)
    model.flat = True
    state = {**state, **await runner.ensure_for_phase(state)}
    state = {**state, "current_phase": "content"}
    state = {**state, **await runner.ensure_for_phase(state)}
    *spoken, last = state["slide_drafts"]
    assert len(spoken) == len(model.of(_AGAIN)) == 7
    assert {each["draft_text"] for each in spoken} == {_SAID}
    assert last["slide_type"] == "cta"
    assert last["draft_text"] != _SAID
    assert len(state["persona_scores"]) == len(spoken)
    assert {each["overall"] for each in state["persona_scores"].values()} == {82}


# Scenario: A curiosity names its source
@pytest.mark.parametrize("mode", ["educational", "curiosities"])
async def test_a_mode_that_cites_needs_a_source(
    db_session: AsyncSession, mode: str
) -> None:
    runner, model, state = await _run(db_session, mode, [])
    with pytest.raises(ValueError, match=ERR_SOURCES_REQUIRED):
        await runner.ensure_for_phase(state)
    assert model.prompts == []


# Scenario: A story may come from the brief alone
async def test_a_story_may_come_from_the_brief_alone(db_session: AsyncSession) -> None:
    runner, model, state = await _run(db_session, "story", [])
    updates = await runner.ensure_for_phase(state)
    assert len(updates["outline"]) == 8
    assert all(_BRIEF in prompt for prompt in model.of(_OUTLINE))
