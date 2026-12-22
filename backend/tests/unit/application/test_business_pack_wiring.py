"""The company pack where a whole run does not reach: re-drafts and reviews.

Gherkin: tests/features/business_prompt_pack.feature
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from rag_backend.application.services.carousel import (
    editorial_workflow_service_helpers as helpers,
)
from rag_backend.application.services.carousel.content_mode_brief import (
    brief_for_project,
)
from rag_backend.application.services.carousel.content_review_step import (
    RedraftTranslator,
)
from rag_backend.application.services.carousel.project_policy import (
    create_time_policy_version,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.modules.business_profile import carousel_profile
from tests.support.insurance_deployment import insurance_project, serve_insurance
from tests.unit.llm_fakes_ae0391 import FakeChat

_LOOP = "rag_backend.agents.feedback_learning.FeedbackLearningLoop"
_EMBEDDINGS = "rag_backend.infrastructure.external.openai_embeddings.OpenAIEmbeddings"
_COMPANY_ONLY = "Translate what the Portuguese says and nothing more"


def _company_project() -> CarouselProject:
    return insurance_project(
        content_mode="educational",
        presentation_policy_version=create_time_policy_version("educational"),
    )


def _personal_project() -> CarouselProject:
    return CarouselProject(topic="T", audience="A", niche="N")


# Scenario: A re-drafted slide is translated with the company pack
async def test_a_redraft_is_translated_with_the_company_pack(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    serve_insurance(monkeypatch)
    prompts: list[str] = []

    def reply(prompt: str) -> str:
        prompts.append(prompt)
        copy = {"slide_index": 1, "heading": "Check it", "body": "Read the policy."}
        return json.dumps({"slides_en": [copy]})

    translate = RedraftTranslator(
        FakeChat(reply=reply), None, brief_for_project(_company_project())
    )
    drafts: list[dict[str, object]] = [
        {"slide_index": 1, "title": "Confira", "draft_text": "Leia a apólice."}
    ]
    assert (await translate(drafts))[1]["heading"] == "Check it"
    assert len(prompts) == 1
    assert _COMPANY_ONLY in prompts[0]


# Scenario: A company review teaches no other author
@pytest.mark.parametrize(
    ("company", "own_name", "stored"),
    [(True, False, 0), (True, True, 1), (False, False, 1)],
)
async def test_a_correction_reaches_only_the_carousels_own_author(
    monkeypatch: pytest.MonkeyPatch, stored: int, *, company: bool, own_name: bool
) -> None:
    if company:
        serve_insurance(monkeypatch)
    project = _company_project() if company else _personal_project()
    name = carousel_profile(project).identity.persona_name if own_name else "Outra"
    monkeypatch.setattr(
        helpers, "load_carousel_project", AsyncMock(return_value=project)
    )
    context = helpers.FeedbackCorrectionContext(
        project_id=str(project.id),
        prior={"current_phase": "content"},
        feedback="Troque o verbo",
        persona=PersonaProfile(id=str(uuid4()), name=name),
        db=AsyncMock(),
    )
    with patch(_LOOP) as loop, patch(_EMBEDDINGS):
        loop.return_value.record_correction = AsyncMock()
        await helpers.record_feedback_correction(MagicMock(), context)
    assert loop.return_value.record_correction.await_count == stored


async def test_a_correction_is_kept_when_the_carousel_cannot_be_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(helpers, "load_carousel_project", AsyncMock(return_value=None))
    context = helpers.FeedbackCorrectionContext(
        project_id="unknown",
        prior={"current_phase": "content"},
        feedback="Troque o verbo",
        persona=PersonaProfile(id=str(uuid4()), name="Pedro"),
        db=AsyncMock(),
    )
    with patch(_LOOP) as loop, patch(_EMBEDDINGS):
        loop.return_value.record_correction = AsyncMock()
        await helpers.record_feedback_correction(MagicMock(), context)
    loop.return_value.record_correction.assert_awaited_once()
