"""Every prompt a company carousel sends, from the outline to the caption.

Gherkin: tests/features/business_prompt_pack.feature
"""

from __future__ import annotations

import json
import re
from unittest.mock import AsyncMock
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
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.infrastructure.cache.ai_response_cache import get_ai_response_cache
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.models.persona_correction import (
    PersonaCorrectionModel,
)
from rag_backend.infrastructure.database.models.persona_rubric import (
    PersonaProfileModel,
)
from rag_backend.modules.business_profile import new_studio_key
from rag_backend.modules.business_profile.bootstrap import carousel_profiles
from rag_backend.modules.studio_companies.domain.answers import StudioAnswers
from rag_backend.modules.studio_companies.domain.profile import studio_profile
from tests.support.insurance_deployment import insurance_project, serve_insurance
from tests.support.studio_company import ANSWERS
from tests.unit.llm_fakes_ae0391 import FakeChat

_VISUAL = {"object": "sheet", "labels": [{"pt": "Bia", "en": "Bia"}]}
_SAMPLE = "AMOSTRA-DO-AUTOR"
_CORRECTION = "CORRECAO-DO-AUTOR"
_STYLE = "Explica a regra e diz o que conferir"
_FOREIGN = re.compile(
    r"Pedro|Marins|Radar IA|\bAI\b|\bIA\b|inteligência artificial|programador|Argon|Google|CWE-Bench|AppSec|Real2Sim|Claude|Cursor"
    r"|Copilot|OpenAI|GitHub|developer|cyberpunk|strong opinion|personal anecdote"
    r"|author's first person|cybersecurity"
    rf"|{_SAMPLE}|{_CORRECTION}",
    re.IGNORECASE,
)
_HOOK = "Quem recebe o seguro?"
_INSURANCE = re.compile(
    r".{0,40}(?:segur(?:o|os|ad[oa])\b|susep|corretor).{0,20}", re.I
)
_SOURCE = {
    "content": "O beneficiário recebe o capital.",
    "title": "Guia do pão",
    "url": "https://www.example.org/guia",
}
_DRAFT = "long_form_notes é OBRIGATÓRIO"
_REPAIR = "You repair individual fields"
_STEPS = (
    _DRAFT,
    _REPAIR,
    "Responda SOMENTE",
    "Translate what the Portuguese says and nothing more",
    "Escreva a legenda do Instagram deste carrossel, em português do Brasil. Quem assina",
)
_PERSONA_STEPS = ("Rewrite", "Score how well the content")


class _Model:
    """Answers each step with what it parses, and keeps every prompt."""

    def __init__(self, slides: int) -> None:
        self.prompts: list[str] = []
        self._slides = slides

    def reply(self, prompt: str) -> str:
        self.prompts.append(prompt)
        if "Score how well the content" in prompt:
            return json.dumps({"overall": 82})
        if "slides_en" in prompt:
            return json.dumps({"slides_en": []})
        if _DRAFT in prompt:
            return json.dumps({
                "draft_text": "Confira o nome na apólice. O prazo é de 30 dias 🎉.",
                "long_form_notes": "Notas do slide.",
            })
        if "candidates" in prompt:
            return json.dumps({"candidates": [{"text": _HOOK}]})
        if "key_points" in prompt:
            return json.dumps([
                {
                    "slide_index": number,
                    "title": f"Regra {number}",
                    "key_points": ["Confira o nome"],
                    "citation": {"source_id": "S1", "label": "Lei 15.040/2024"},
                    "visual": _VISUAL,
                }
                for number in range(1, self._slides + 1)
            ])
        return "Confira o nome na apólice."


async def _author(session: AsyncSession) -> PersonaProfile:
    row = PersonaProfileModel(
        id=str(uuid4()), name="Pedro", writing_samples=[_SAMPLE], tone_attributes={}
    )
    session.add(row)
    session.add(PersonaCorrectionModel(persona_id=row.id, corrected_text=_CORRECTION))
    await session.flush()
    return PersonaProfile(id=row.id, name="Pedro", writing_samples=[_SAMPLE])


async def _run(
    session: AsyncSession, project: CarouselProject, persona: PersonaProfile | None
) -> tuple[_Model, list[dict[str, object]]]:
    """Write a carousel from its outline to its caption: what was sent and written."""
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
                brief="Explicar quem recebe",
                sources=[_SOURCE],
                persona=persona,
            ),
            gate_repair_tracing=dict,
            draft_concurrency=1,
        )
    )
    state: CarouselWorkflowState = {
        "project_id": str(project.id),
        "current_phase": "outline",
    }
    state = {**state, **await runner.ensure_for_phase(state)}
    state = {**state, "current_phase": "content"}
    state = {**state, **await runner.ensure_for_phase(state)}
    return model, state["localized_slides"]


# Scenario: No prompt of a company run holds another author's words
# Scenario: Every slide is drafted with the company voice guide
@pytest.mark.parametrize("mode", ["educational", "news_analysis", "curiosities"])
@pytest.mark.parametrize("with_persona", [True, False])
async def test_no_prompt_of_a_company_run_is_personal(
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
    mode: str,
    *,
    with_persona: bool,
) -> None:
    serve_insurance(monkeypatch)
    monkeypatch.setattr(phase_artifact_runner, "OpenAIEmbeddings", AsyncMock)
    get_ai_response_cache().clear()
    project = await PostgresCarouselRepository(session=db_session).create_project(
        insurance_project(
            content_mode=mode,
            presentation_policy_version=create_time_policy_version(mode),
        )
    )
    author = await _author(db_session) if with_persona else None
    model, slides = await _run(db_session, project, author)
    assert slides
    assert all(slide["visual"] == _VISUAL for slide in slides)
    foreign = {found for prompt in model.prompts for found in _FOREIGN.findall(prompt)}
    assert foreign == set()
    steps = (*_STEPS, *_PERSONA_STEPS) if with_persona else _STEPS
    for step in steps:
        assert any(step in prompt for prompt in model.prompts), step
    guided = [p for p in model.prompts if _DRAFT in p or _REPAIR in p]
    assert all(_STYLE in prompt for prompt in guided)


# Scenario: A company made in the studio gets its whole carousel written
# Scenario: A slide names who published its source
@pytest.mark.parametrize("mode", ["educational", "news_analysis", "curiosities"])
@pytest.mark.parametrize("speaker", ["company", "person"])
async def test_a_company_of_the_studio_gets_its_carousel_written(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch, mode: str, speaker: str
) -> None:
    monkeypatch.setattr(phase_artifact_runner, "OpenAIEmbeddings", AsyncMock)
    get_ai_response_cache().clear()
    answers = StudioAnswers.model_validate({**ANSWERS, "speaker": speaker})
    project = CarouselProject(
        topic="Fermento natural",
        audience="Iniciantes",
        niche="Pão",
        content_mode=mode,
        presentation_policy_version=create_time_policy_version(mode),
    )
    carousel_profiles().stamp(project, studio_profile(new_studio_key(), answers))
    stored = await PostgresCarouselRepository(session=db_session).create_project(
        project
    )

    model, slides = await _run(db_session, stored, None)

    assert len(slides) == brief_for_project(stored).policy.slide_count
    assert {
        found for text in model.prompts for found in _FOREIGN.findall(text)
    } == set()
    asked = [text.replace(_HOOK, "") for text in model.prompts]
    assert {found for text in asked for found in _INSURANCE.findall(text)} == set()
    for step in (_DRAFT, "Responda SOMENTE", "Escreva a legenda do Instagram"):
        assert any(step in prompt for prompt in model.prompts), step
    planned = [text for text in model.prompts if "source_id" in text]
    assert all("Origem: Guia do pão | example.org" in text for text in planned)
