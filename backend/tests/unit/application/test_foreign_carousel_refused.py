"""Every generate, export and publish entry refuses another company's carousel.

Gherkin: tests/features/business_profile_snapshot.feature
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID

import pytest

from rag_backend.application.services.carousel import editorial_finalize
from rag_backend.application.services.carousel.artifact_build_service import (
    CarouselArtifactBuildService,
)
from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowConfig,
    EditorialWorkflowService,
)
from rag_backend.application.services.carousel.editorial_workflow_types import (
    EditorialWorkflowStartInput,
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.refinement_service import (
    CarouselRefinementService,
)
from rag_backend.application.tools.carousel.access import (
    CarouselToolAccessContext,
    load_authorized_project,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.autopilot.infrastructure.carousel_source import (
    PublishingCarouselSource,
)
from rag_backend.modules.business_profile import (
    CarouselProfileError,
    ForeignProfileError,
)
from rag_backend.modules.editorial.public import ensure_deployed_profile
from rag_backend.modules.publishing.infrastructure.instagram_target import (
    load_instagram_publish_target,
)
from rag_backend.modules.publishing.infrastructure.legacy_publishing_acl import (
    LegacyPublishingAcl,
)
from rag_backend.modules.publishing.infrastructure.story_image_target import (
    prepare_story_image,
)

_ID = "00000000-0000-4000-8000-000000000648"
_START = EditorialWorkflowStartInput(
    topic="t", audience="a", brief="b", sources=[], user_id="u"
)


def _foreign() -> CarouselProject:
    return CarouselProject(
        topic="t", audience="a", niche="n", business_profile_key="seguros-de-vida"
    )


def _session() -> MagicMock:
    session = MagicMock()
    session.get = AsyncMock(
        side_effect=lambda _model, project_id: _foreign() if project_id == _ID else None
    )
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    return session


def _engine() -> tuple[EditorialWorkflowService, MagicMock]:
    service = EditorialWorkflowService(EditorialWorkflowConfig(llm=MagicMock()))
    orchestrator = MagicMock()
    orchestrator.get_state = AsyncMock(return_value=None)
    service._orchestrator = orchestrator
    return service, orchestrator


async def _start(service: EditorialWorkflowService, db: MagicMock) -> object:
    return await service.start_workflow(_ID, _START, db)


async def _resume(service: EditorialWorkflowService, db: MagicMock) -> object:
    return await service.resume_workflow(
        ResumeWorkflowInput(project_id=_ID, action="approve", reviewer_id="u", db=db)
    )


async def _redrive(service: EditorialWorkflowService, db: MagicMock) -> object:
    return await service.redrive_pending_phase(_ID, db)


# Scenario: Another company's carousel is refused
@pytest.mark.parametrize("run", [_start, _resume, _redrive])
async def test_the_engine_refuses_before_any_model_call(
    run: Callable[[EditorialWorkflowService, MagicMock], Awaitable[object]],
) -> None:
    service, orchestrator = _engine()
    with pytest.raises(ForeignProfileError):
        await run(service, _session())

    called = {call[0] for call in orchestrator.method_calls}
    assert called <= {"get_state"}


async def _export(session: MagicMock) -> object:
    request = MagicMock(project=_foreign())
    return await CarouselArtifactBuildService().build_and_activate(session, request)


async def _release(session: MagicMock) -> object:
    return await LegacyPublishingAcl(session, MagicMock()).release_public(
        _foreign(), _ID
    )


async def _instagram(session: MagicMock) -> object:
    return await load_instagram_publish_target(session, _ID)


async def _story(session: MagicMock) -> object:
    return await prepare_story_image(session, _ID)


# Scenario: Another company's carousel is refused
@pytest.mark.parametrize("run", [_export, _release, _instagram, _story])
async def test_export_and_publish_refuse_before_any_write(
    run: Callable[[MagicMock], Awaitable[object]],
) -> None:
    session = _session()
    with pytest.raises(CarouselProfileError) as refused:
        await run(session)
    assert refused.value.code == ForeignProfileError.code
    session.execute.assert_not_awaited()
    session.commit.assert_not_awaited()


def _refinement() -> tuple[CarouselRefinementService, MagicMock]:
    repo = MagicMock()
    repo.get_project_by_id = AsyncMock(return_value=_foreign())
    config = MagicMock(repository=repo)
    return CarouselRefinementService(config), config


async def _render(service: CarouselRefinementService) -> object:
    return await service.re_render_slides(UUID(_ID))


async def _image(service: CarouselRefinementService) -> object:
    return await service.regenerate_slide_image(UUID(_ID), 1, "darker")


async def _design(service: CarouselRefinementService) -> object:
    return await service.refine_carousel_design(UUID(_ID), "bigger")


# Scenario: Another company's carousel is refused
@pytest.mark.parametrize("run", [_render, _image, _design])
async def test_render_and_refinement_refuse_before_any_work(
    run: Callable[[CarouselRefinementService], Awaitable[object]],
) -> None:
    service, config = _refinement()
    with pytest.raises(ForeignProfileError):
        await run(service)
    assert [call[0] for call in config.mock_calls] == ["repository.get_project_by_id"]


# Scenario: Another company's carousel is refused
async def test_finalize_refuses_before_rendering(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = MagicMock()
    repo.get_project_by_id = AsyncMock(return_value=_foreign())
    monkeypatch.setattr(
        editorial_finalize, "PostgresCarouselRepository", lambda *_a, **_k: repo
    )
    with pytest.raises(ForeignProfileError):
        await editorial_finalize.finalize_carousel_after_images_approval(
            _session(), _ID
        )
    assert [call[0] for call in repo.mock_calls] == ["get_project_by_id"]


# Scenario: Another company's carousel is refused
async def test_the_chat_tools_answer_with_the_stable_code() -> None:
    project = _foreign()
    project.owner_id = "u"
    repo = MagicMock()
    repo.get_project_by_id = AsyncMock(return_value=project)
    answer = await load_authorized_project(
        _ID, repo, CarouselToolAccessContext(owner_user_id="u")
    )
    assert answer == "carousel_profile_not_served_here"


# Scenario: A refused carousel does not hold up the ones behind it
async def test_a_publish_sweep_gets_the_refusal_and_goes_on() -> None:
    source = PublishingCarouselSource(_session(), "https://example.test")
    snapshot = await source.load(_ID)
    assert snapshot is not None
    assert snapshot.refusal == ForeignProfileError.code
    assert (snapshot.workflow_status, snapshot.image_urls) == ("", ())


# Scenario: Another company's carousel is refused
async def test_a_missing_carousel_is_left_for_the_engine_to_report() -> None:
    session = _session()
    session.get = AsyncMock(return_value=None)
    await ensure_deployed_profile(session, _ID)
    await ensure_deployed_profile(None, _ID)
    session.get.assert_awaited_once()
