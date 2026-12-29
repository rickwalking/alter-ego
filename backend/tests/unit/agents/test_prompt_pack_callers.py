"""Every caller asks for the prompts of the carousel's own pack.

Gherkin: tests/features/prompt_packs.feature
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from rag_backend.agents.content_draft_agent import ContentDraftAgent
from rag_backend.agents.outline_agent import OutlineAgent
from rag_backend.agents.prompts.pack_errors import (
    PromptPackError,
)
from rag_backend.application.services.carousel import (
    content_mode_brief,
    phase_artifact_runner,
)
from rag_backend.application.services.carousel.content_mode_brief import (
    brief_for_project,
    load_content_mode_brief,
)
from rag_backend.application.services.carousel.editorial_workflow_generators import (
    SlideDraftGenerationParams,
    generate_slide_drafts,
)
from rag_backend.application.services.carousel.editorial_workflow_types import (
    EditorialWorkflowStartInput,
)
from rag_backend.application.services.carousel.outline_by_mode import (
    ModeOutlineRequest,
    generate_outline_for_mode,
)
from rag_backend.application.services.carousel.presentation_policy_types import (
    PresentationPolicyError,
)
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
)
from rag_backend.application.tools.carousel.access import CarouselToolAccessContext
from rag_backend.application.tools.carousel.generate_carousel import (
    build_generate_carousel_tool,
)
from rag_backend.domain.constants.presentation_policy import (
    CREATE_TIME_PRESENTATION_POLICY_VERSION,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.pov_prompts import SizedOutlineRequest
from rag_backend.domain.models.prompt_scope import PromptScope
from rag_backend.modules.business_profile import deployed_profile
from tests.support.insurance_deployment import insurance_project, serve_insurance
from tests.support.retail_company import RETAIL_VOICE

_OTHER = PromptScope(pack="business/v1", mode="educational", voice=RETAIL_VOICE)


# Scenario: The fixed contract uses the profile's pack
async def test_the_fixed_contract_never_uses_the_personal_prompts() -> None:
    llm = MagicMock(ainvoke=AsyncMock())
    request = SizedOutlineRequest(
        topic="Beneficiário", audience="Adultos", brief="", prompts=_OTHER
    )
    with pytest.raises(PromptPackError, match="business/v1"):
        await OutlineAgent(llm).generate_outline_for(request)
    with pytest.raises(PromptPackError, match="business/v1"):
        await ContentDraftAgent(llm).draft_slide(2, "Título", [], prompts=_OTHER)
    llm.ainvoke.assert_not_awaited()


# Scenario: The fixed contract uses the profile's pack
async def test_the_callers_pass_the_pack_of_a_fixed_contract(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_insurance(monkeypatch)
    brief = brief_for_project(insurance_project())
    assert not brief.has_roles
    outliner = MagicMock(generate_outline_for=AsyncMock(return_value=[]))
    await generate_outline_for_mode(
        outliner,
        ModeOutlineRequest(
            workflow_input=EditorialWorkflowStartInput(
                topic="t", audience="a", brief="b", sources=[]
            ),
            brief=brief,
        ),
    )
    assert outliner.generate_outline_for.await_args.args[0].prompts == brief.prompts
    drafter = MagicMock(draft_slide=AsyncMock(return_value={"draft_text": "x"}))
    outline: list[dict[str, object]] = [{"slide_index": 1, "title": "t"}]
    await generate_slide_drafts(
        drafter, SlideDraftGenerationParams(outline=outline, mode=brief)
    )
    assert drafter.draft_slide.await_args.kwargs["prompts"] == brief.prompts


# Scenario: An unreadable contract does not fall back to the personal prompts
async def test_an_unreadable_contract_is_only_ignored_for_the_personal_pack(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    load = AsyncMock(return_value=CarouselProject(topic="t", audience="a", niche="n"))
    monkeypatch.setattr(
        content_mode_brief,
        "project_policy",
        MagicMock(side_effect=PresentationPolicyError("unreadable")),
    )
    monkeypatch.setattr(content_mode_brief, "load_carousel_project", load)
    assert await load_content_mode_brief(MagicMock(), "p") is None
    serve_insurance(monkeypatch)
    load.return_value = insurance_project()
    with pytest.raises(PresentationPolicyError):
        await load_content_mode_brief(MagicMock(), "p")


# Scenario: LinkedIn posts belong to the personal profile
@pytest.mark.parametrize(
    ("insurance", "generator"), [(False, "generator"), (True, None)]
)
async def test_only_the_personal_pack_gets_linkedin_posts(
    monkeypatch: pytest.MonkeyPatch, insurance: bool, generator: str | None
) -> None:
    if insurance:
        serve_insurance(monkeypatch)
    project = (
        insurance_project()
        if insurance
        else CarouselProject(topic="t", audience="a", niche="n")
    )
    monkeypatch.setattr(
        phase_artifact_runner,
        "load_content_mode_brief",
        AsyncMock(return_value=brief_for_project(project)),
    )
    container = MagicMock(linkedin_post_generator=lambda: "generator")
    monkeypatch.setattr(
        "rag_backend.infrastructure.container.get_container", lambda: container
    )
    build = AsyncMock(return_value={})
    monkeypatch.setattr(
        phase_artifact_runner, "build_editorial_distribution_updates", build
    )
    config = MagicMock(db=MagicMock(), workflow_input=None)
    runner = phase_artifact_runner.PhaseArtifactRunner(config)
    slides: list[object] = [{"slide_index": 1}]

    await runner._build_distribution_if_needed({}, slides, (slides, {}))
    assert build.await_args.kwargs["linkedin_generator"] == generator

    build.reset_mock()
    written = {"caption": "c", "blog_markdown": "b"}
    await runner._build_distribution_if_needed(written, slides, (slides, {}))
    assert build.await_count == (0 if insurance else 1)


# Scenario: A chat carousel follows its profile
async def test_a_chat_carousel_follows_its_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = MagicMock(create_project=AsyncMock(side_effect=lambda project: project))
    chat = build_generate_carousel_tool(
        repo, CarouselToolAccessContext(owner_user_id="u")
    )
    request = {"topic": "t", "audience": "a", "niche": "n"}

    await chat.ainvoke(request)
    personal = repo.create_project.await_args.args[0]
    assert (
        personal.presentation_policy_version == CREATE_TIME_PRESENTATION_POLICY_VERSION
    )
    assert personal.slide_count is None

    serve_insurance(monkeypatch)
    await chat.ainvoke(request)
    insured = repo.create_project.await_args.args[0]
    default = deployed_profile().editorial.default_mode
    assert insured.content_mode == default
    assert insured.presentation_policy_version == create_time_policy_version(default)
    brief = brief_for_project(insured)
    assert brief.has_roles
    assert brief.policy.slide_count == insured.slide_count
    assert brief.prompts.pack == "business/v4"
