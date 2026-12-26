"""A company's slide keeps what the model wrote and reads what it cites.

Gherkin: tests/features/company_copy_quality_ae0677.feature
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.content_draft_agent import ContentDraftAgent
from rag_backend.agents.source_synthesis_agent import SourceSynthesisAgent
from rag_backend.application.services.carousel import phase_artifact_runner
from rag_backend.application.services.carousel.claims_gate import with_cited_sources
from rag_backend.application.services.carousel.content_mode_brief import (
    ContentModeBrief,
    brief_for_project,
)
from rag_backend.application.services.carousel.editorial_distribution_generation import (
    CaptionDrafts,
    _generate_caption,
)
from rag_backend.application.services.carousel.editorial_workflow_support import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.localized_slide_builder import (
    PRESENTATION_PT_KEY,
    build_localized_slides,
)
from rag_backend.application.services.carousel.phase_artifact_runner import (
    PhaseArtifactRunner,
    PhaseArtifactRunnerConfig,
)
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
)
from rag_backend.application.services.carousel.research_synthesis import (
    synthesize_research,
)
from rag_backend.application.services.carousel.slide_policy_context import (
    slide_policy_context,
)
from rag_backend.application.services.carousel.workflow_state import (
    get_initial_carousel_state,
)
from rag_backend.application.services.carousel_template.prompts import (
    build_caption_prompt,
)
from rag_backend.domain.constants.carousel_workflow import PHASE_CONTENT
from rag_backend.domain.life_insurance_claims import SlideClaims, claim_findings
from rag_backend.domain.models import CarouselProject
from rag_backend.infrastructure.cache.ai_response_cache import get_ai_response_cache
from rag_backend.modules.business_profile import carousel_profile, seed_sources
from tests.support.insurance_deployment import insurance_project, serve_insurance
from tests.unit.llm_fakes_ae0391 import FakeChat

pytestmark = pytest.mark.unit

_POINTS = [
    {
        "icon_name": "eye",
        "title": "Leia a cláusula de carência.",
        "body": "Veja o prazo.",
    },
    {
        "icon_name": "eye",
        "title": "Atualize o estado civil",
        "body": "Avise por carta.",
    },
    {"icon_name": "eye", "title": "Guarde o comprovante", "body": "Ele prova o envio."},
]
_CONDITION = "beneficiários indicados ou legais"


def _answer(points: object) -> str:
    return json.dumps({"draft_text": "O que conferir.", "summary_points": points})


def _insurance_brief(monkeypatch: pytest.MonkeyPatch) -> ContentModeBrief:
    serve_insurance(monkeypatch)
    return brief_for_project(
        insurance_project(
            content_mode="educational",
            presentation_policy_version=create_time_policy_version("educational"),
        )
    )


def _personal_brief() -> ContentModeBrief:
    return brief_for_project(
        CarouselProject(
            topic="t",
            audience="a",
            niche="n",
            content_mode="pov",
            presentation_policy_version=create_time_policy_version("pov"),
        )
    )


async def _draft(
    brief: ContentModeBrief, slide: dict[str, object], answer: str
) -> tuple[dict[str, object], str]:
    """The draft of ``slide`` and the prompt that asked for it."""
    get_ai_response_cache().clear()
    prompts: list[str] = []

    def reply(prompt: str) -> str:
        prompts.append(prompt)
        return answer

    index = slide["slide_index"]
    assert isinstance(index, int)
    draft = await ContentDraftAgent(llm=FakeChat(reply=reply)).draft_slide(
        slide_index=index,
        title="Confira três pontos",
        key_points=["Atualize o estado civil se houver separação."],
        policy=slide_policy_context(brief, slide),
        prompts=brief.prompts,
    )
    return draft, prompts[0]


# Scenario: The points the model wrote are the points of the slide
async def test_a_slide_shows_the_points_the_model_wrote(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    slide: dict[str, object] = {
        "slide_index": 7,
        "slide_type": "summary",
        "title": "Confira três pontos",
        "role": "save",
    }
    draft, _ = await _draft(_insurance_brief(monkeypatch), slide, _answer(_POINTS))
    shown = build_localized_slides([{**slide, **draft}])[0][PRESENTATION_PT_KEY]
    assert isinstance(shown, dict)
    assert [point["title"] for point in shown["summary_points"]] == [
        "Leia a cláusula de carência",
        "Atualize o estado civil",
        "Guarde o comprovante",
    ]


# Scenario: The points the model wrote are the points of the slide
async def test_an_unknown_icon_and_a_fourth_point_are_left_out(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    written = [{**point, "icon_name": "calendar"} for point in _POINTS]
    slide: dict[str, object] = {"slide_index": 7, "role": "save"}
    answer = _answer([*written, _POINTS[0]])
    draft, _ = await _draft(_insurance_brief(monkeypatch), slide, answer)
    points = draft["summary_points"]
    assert isinstance(points, list)
    assert len(points) == len(_POINTS)
    assert all("icon_name" not in point for point in points)


# Scenario: The points the model wrote are the points of the slide
async def test_a_slide_that_was_not_asked_for_points_has_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    slide: dict[str, object] = {"slide_index": 3, "role": "rule"}
    draft, _ = await _draft(_insurance_brief(monkeypatch), slide, _answer(_POINTS))
    assert "summary_points" not in draft


# Scenario: An answer without enough points
@pytest.mark.parametrize(
    "points",
    [
        None,
        "três pontos",
        _POINTS[:2],
        [*_POINTS[:2], {"title": "Sem texto"}],
        [*_POINTS[:2], {"title": " ", "body": "Sem título"}],
        [*_POINTS[:2], "solto"],
    ],
)
async def test_too_few_points_are_left_out(
    monkeypatch: pytest.MonkeyPatch, points: object
) -> None:
    slide: dict[str, object] = {"slide_index": 7, "role": "save"}
    draft, _ = await _draft(_insurance_brief(monkeypatch), slide, _answer(points))
    assert "summary_points" not in draft


# Scenario: The personal carousels are written as before
async def test_the_personal_draft_leaves_the_points_out() -> None:
    brief = _personal_brief()
    slide: dict[str, object] = {"slide_index": 7}
    draft, _ = await _draft(brief, slide, _answer(_POINTS))
    assert draft["draft_text"] == "O que conferir."
    assert "summary_points" not in draft


# Scenario: The writer reads the article the slide cites
async def test_the_prompt_shows_the_cited_article(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    brief = _insurance_brief(monkeypatch)
    profile = carousel_profile(insurance_project())
    state = {
        "claim_rules": {"rules": "life_insurance/v1"},
        "brief": {"sources": seed_sources(profile)},
    }
    slide: dict[str, object] = {
        "slide_index": 5,
        "role": "rule",
        "citation": {"source_id": "S1", "label": "Lei 15.040/2024, art. 115, § 3º"},
    }
    _, blind = await _draft(brief, slide, _answer(None))
    assert _CONDITION not in blind
    checked = with_cited_sources(brief, state)
    assert checked is not None
    _, prompt = await _draft(checked, slide, _answer(None))
    assert _CONDITION in prompt
    assert "Art. 116" not in prompt
    _, uncited = await _draft(
        checked, {"slide_index": 7, "role": "save"}, _answer(None)
    )
    assert _CONDITION not in uncited


# Scenario: The writer reads the article the slide cites
async def test_the_workflow_gives_the_writer_the_cited_sources(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    brief = _insurance_brief(monkeypatch)
    monkeypatch.setattr(
        phase_artifact_runner, "load_content_mode_brief", AsyncMock(return_value=brief)
    )
    drafted = AsyncMock(return_value=[])
    monkeypatch.setattr(phase_artifact_runner, "generate_slide_drafts", drafted)
    runner = PhaseArtifactRunner(
        PhaseArtifactRunnerConfig(
            outline_agent=MagicMock(),
            content_agent=MagicMock(),
            llm=MagicMock(),
            workflow_input=EditorialWorkflowStartInput(
                topic="t", audience="a", brief="b", sources=[]
            ),
        )
    )
    state = get_initial_carousel_state("", None)
    state.update({
        "current_phase": PHASE_CONTENT,
        "outline": [{"slide_index": 5, "title": "t", "key_points": ["x"]}],
        "claim_rules": {"rules": "life_insurance/v1"},
        "brief": {"sources": seed_sources(carousel_profile(insurance_project()))},
    })
    await runner.ensure_for_phase(state)
    mode = drafted.call_args.args[1].mode
    assert _CONDITION in mode.cited_sources["S1"]


# Scenario: The writer reads the article the slide cites
def test_a_carousel_without_claim_rules_keeps_its_brief() -> None:
    brief = _personal_brief()
    assert with_cited_sources(brief, {"brief": {"sources": []}}) is brief
    assert with_cited_sources(None, {}) is None


# Scenario: The caption ends with the profile's own sentence
def test_the_caption_asks_for_the_profiles_sentence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_insurance(monkeypatch)
    project = insurance_project(title="Quem recebe?")
    prompt = build_caption_prompt(project, [(1, "Quem recebe?")]).text
    assert "Siga @segurosdevida.demo para entender a sua apólice." in prompt
    assert "UMA chamada para ação" not in prompt


_CAPTION_DRAFTS: list[dict[str, object]] = [
    {"slide_index": 1, "presentation_pt": {"heading": "Quem recebe?", "body": ""}},
    {
        "slide_index": 2,
        "presentation_pt": {
            "heading": "A lei define a ordem",
            "body": "Vale quando ninguém foi indicado.",
        },
    },
    {
        "slide_index": 3,
        "presentation_pt": {"heading": "Confira", "body": ""},
        "summary_points": _POINTS,
    },
]


async def _caption_prompt(project: CarouselProject) -> str:
    llm = MagicMock()
    llm.ainvoke = AsyncMock(return_value=MagicMock(content="legenda"))
    await _generate_caption(llm, project, CaptionDrafts(_CAPTION_DRAFTS))
    return str(llm.ainvoke.call_args.args[0][0].content)


# Scenario: The caption is written from the texts of the slides
async def test_a_companys_caption_reads_the_slide_texts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_insurance(monkeypatch)
    prompt = await _caption_prompt(insurance_project(title="Quem recebe?"))
    assert "Vale quando ninguém foi indicado." in prompt
    for point in _POINTS:
        assert f"{point['title']}: {point['body']}" in prompt


# Scenario: The caption of a personal carousel is asked for as before
async def test_a_personal_caption_reads_the_titles_only() -> None:
    project = CarouselProject(title="Quem recebe?", topic="t", audience="a", niche="n")
    prompt = await _caption_prompt(project)
    assert "A lei define a ordem" in prompt
    assert "Vale quando ninguém foi indicado." not in prompt
    headings = [(1, "Quem recebe?"), (2, "A lei define a ordem"), (3, "Confira")]
    assert prompt == build_caption_prompt(project, headings).text


# Scenario: A shipped source needs no summary
async def test_only_a_given_source_is_summed_up(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_insurance(monkeypatch)
    shipped = seed_sources(carousel_profile(insurance_project()))
    agent = AsyncMock(spec=SourceSynthesisAgent)
    agent.extract_key_points.return_value = {"key_points": ["x"], "summary": "y"}
    given = {"title": "Dada", "content": "Art. 1 Texto", "source_type": "document"}
    findings = await synthesize_research(agent, [given, *shipped])
    agent.extract_key_points.assert_awaited_once()
    assert findings[0] == {"source": "Dada", "key_points": ["x"], "summary": "y"}
    assert len(findings) == len(shipped) + 1
    points = findings[1]["key_points"]
    assert isinstance(points, list)
    assert points
    assert all(str(point).startswith("Art. ") for point in points)


# Scenario: A promise to pay the amount is refused
@pytest.mark.parametrize(
    "text",
    [
        "Comprovar subsistência garante o valor",
        "A lei garante o capital",
        "Proving subsistence guarantees the amount",
    ],
)
def test_a_promise_of_the_amount_is_refused(text: str) -> None:
    codes = [found.code for found in claim_findings(SlideClaims((text,)), {})]
    assert codes == ["claim_guarantee"]


# Scenario: A promise to pay the amount is refused
@pytest.mark.parametrize(
    "text",
    [
        "Comprovar subsistência não garante o valor",
        "The insurer guarantees the amount written in the policy",
    ],
)
def test_a_denied_or_contractual_amount_is_kept(text: str) -> None:
    assert claim_findings(SlideClaims((text,)), {}) == []
