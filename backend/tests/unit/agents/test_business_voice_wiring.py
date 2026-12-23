"""Every step that judges or repairs reads the pack from the carousel's profile.

Gherkin: tests/features/business_prompt_pack.feature
"""

from __future__ import annotations

from dataclasses import replace
from unittest.mock import AsyncMock, MagicMock

import pytest
from langchain_core.language_models import BaseChatModel

import rag_backend.application.services.carousel.content_mode_brief as brief_module
import rag_backend.application.services.carousel.phase_artifact_runner as runner_module
from rag_backend.agents.persona_agent import PersonaAgent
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
from rag_backend.application.services.carousel.slide_fix_loop import (
    LoopContext,
    fix_slide,
)
from rag_backend.application.services.carousel.slide_fix_types import (
    SlideFixSettings,
    SlideIssue,
    SlideTarget,
)
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.modules.editorial.infrastructure import carousel_slide_fix
from tests.support.insurance_deployment import insurance_project, serve_insurance
from tests.unit.application.copy_hygiene_fixtures_ae0401 import prod_deck
from tests.unit.application.test_slide_fix_service_ae0401 import _deck_context
from tests.unit.llm_fakes_ae0391 import FakeChat

_PACK = "business/v3"


class _QueueChat(FakeChat):
    """A model whose queue has a next one."""

    def as_fallback(self) -> BaseChatModel | None:
        return FakeChat(model_name="next")


@pytest.fixture
def _insurance(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)
    brief = brief_for_project(insurance_project())
    load = AsyncMock(return_value=brief)
    monkeypatch.setattr(runner_module, "load_content_mode_brief", load)
    monkeypatch.setattr(brief_module, "load_content_mode_brief", load)


# Scenario: Every step that judges or repairs uses the carousel's own pack
@pytest.mark.usefixtures("_insurance")
async def test_an_edited_slide_is_scored_with_the_company_pack(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[PersonaAgent] = []

    async def record(agent: PersonaAgent, content: str) -> dict[str, object]:
        seen.append(agent)
        if len(seen) == 1:
            raise TimeoutError
        return {"overall": 80.0, "suggestions": []}

    monkeypatch.setattr(PersonaAgent, "evaluate_match", record)
    runner = PhaseArtifactRunner(
        PhaseArtifactRunnerConfig(
            outline_agent=MagicMock(),
            content_agent=MagicMock(),
            llm=_QueueChat(),
            workflow_input=EditorialWorkflowStartInput(
                topic="t",
                audience="a",
                brief="b",
                sources=[],
                persona=PersonaProfile(name="Pedro"),
            ),
        )
    )
    await runner.rescore_edited_content({
        "project_id": "p",
        "current_phase": "content",
        "slide_drafts": [{"draft_text": "O prazo é de trinta dias."}],
    })
    assert [agent.prompts.pack for agent in seen] == [_PACK, _PACK]


# Scenario: Every step that judges or repairs uses the carousel's own pack
@pytest.mark.usefixtures("_insurance")
@pytest.mark.parametrize("persona", [None, PersonaProfile(name="Pedro")])
async def test_the_slide_fix_uses_the_company_pack(
    monkeypatch: pytest.MonkeyPatch, persona: PersonaProfile | None
) -> None:
    monkeypatch.setattr(
        carousel_slide_fix.PovInputsAcl,
        "project_persona",
        AsyncMock(return_value=persona),
    )
    request = carousel_slide_fix.SlideFixRequest(
        session=MagicMock(),
        project_id="p",
        expected_version=1,
        phase="content",
        model_factory=_QueueChat,
    )
    tools = await carousel_slide_fix._tools(request, _QueueChat())
    assert tools.prompts.pack == _PACK
    assert "Explica a regra e diz o que conferir" in tools.style_guide
    assert "Pedro" not in tools.style_guide
    if persona is None:
        assert tools.scorer is None
        return
    scorer = tools.scorer
    assert isinstance(scorer, carousel_slide_fix._PersonaScorer)
    for judge in (scorer._agent, scorer._fallback):
        assert isinstance(judge, PersonaAgent)
        assert judge.prompts.pack == _PACK


# Scenario: Every step that judges or repairs uses the carousel's own pack
@pytest.mark.usefixtures("_insurance")
async def test_the_slide_fix_loop_sends_the_company_prompt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        carousel_slide_fix.PovInputsAcl, "project_persona", AsyncMock(return_value=None)
    )
    model = _QueueChat()
    request = carousel_slide_fix.SlideFixRequest(
        session=MagicMock(),
        project_id="p",
        expected_version=1,
        phase="content",
        model_factory=lambda: model,
    )
    tools = await carousel_slide_fix._tools(request, model)
    rewriter = MagicMock(rewrite=AsyncMock(return_value="not json"))
    deck = prod_deck()
    target = SlideTarget(
        slide_index=2,
        record=deck[1],
        issues=(SlideIssue(code="body_too_short", message="m"),),
    )
    await fix_slide(
        target,
        LoopContext(
            deck=_deck_context(deck, scored=False),
            tools=replace(tools, rewriter=rewriter, escalation_rewriter=None),
            settings=SlideFixSettings(attempts=1, escalation_attempts=0),
        ),
    )
    prompt = rewriter.rewrite.await_args.args[0]
    assert "A company signs the slide" in prompt
    assert "Explica a regra e diz o que conferir" in prompt


# Scenario: The company's voice changes the wording only
def test_the_voice_guide_forbids_adding_to_a_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_insurance(monkeypatch)
    scope = brief_for_project(insurance_project()).prompts
    guide = PersonaAgent.company_style_guide(scope, None)
    assert "add no sentence, advice, step or reminder" in guide
    assert "keep every fact, condition and deadline exactly" in guide
    assert "confira na sua apólice" not in guide
