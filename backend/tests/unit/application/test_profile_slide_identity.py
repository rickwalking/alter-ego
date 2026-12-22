"""Slides show the identity of the carousel's own profile.

Gherkin: tests/features/profile_slide_identity.feature
"""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from PIL import Image

from rag_backend.application.services.carousel import (
    carousel_export_assets,
    final_review_avatar,
)
from rag_backend.application.services.carousel.content_mode_brief import (
    brief_for_project,
)
from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowConfig,
    EditorialWorkflowService,
)
from rag_backend.application.services.carousel.editorial_workflow_types import (
    ResumeWorkflowInput,
)
from rag_backend.application.services.carousel.final_review_avatar import (
    ReviewDecision,
    ensure_final_review_avatar,
)
from rag_backend.application.services.carousel.nodes.design import run_design
from rag_backend.application.services.carousel_template.builder import (
    CarouselTemplateBuilder,
)
from rag_backend.application.services.carousel_template.strategies.cta import (
    CtaCenteredStrategy,
)
from rag_backend.application.services.carousel_template.strategies.cta_follow import (
    CtaFollowStrategy,
)
from rag_backend.application.services.carousel_template.strategies.registry import (
    bootstrap_strategies,
)
from rag_backend.domain.models import CarouselProject
from rag_backend.modules.autopilot.infrastructure.project_inputs import (
    SqlProjectInputs,
)
from rag_backend.modules.business_profile import MissingAvatarError
from tests.support.identity_scan import find_identity
from tests.support.insurance_deployment import insurance_project, serve_insurance
from tests.support.personal_baseline.render import deck_html, slide_data

_LAYOUTS = [CtaCenteredStrategy(), CtaFollowStrategy()]
_SENTENCE = {
    "pt": "Siga @segurosdevida.demo para entender a sua apólice.",
    "en": "Follow @segurosdevida.demo to understand your policy.",
}
_POLICY = "hero_lower_third_v4"
_ALT = re.compile(r'alt="([^"]+)"')
_EXIF_ARTIST = 0x013B
_MARK = "seguros-de-vida-mark.svg"


@pytest.fixture
def insurance(monkeypatch: pytest.MonkeyPatch) -> None:
    serve_insurance(monkeypatch)


def _deck(project: CarouselProject, language: str) -> str:
    count = brief_for_project(project).policy.slide_count
    return run_design(
        project,
        [slide_data(project, n, language) for n in range(1, count + 1)],
        template=CarouselTemplateBuilder(),
        language=language,
        strategy_registry=bootstrap_strategies(),
    )


def _alt_texts(page: str) -> list[str]:
    return _ALT.findall(page)


def _cta(
    layout: CtaCenteredStrategy | CtaFollowStrategy, project: CarouselProject
) -> str:
    return layout.render({"number": "7"}, project, {}, options={"total_slides": 7})


# Scenario: Insurance CTA
@pytest.mark.parametrize("language", ["pt", "en"])
@pytest.mark.parametrize("mode", ["educational", "news_analysis"])
@pytest.mark.parametrize(
    "policy", ["hero_lower_third_v1", "hero_lower_third_v3", _POLICY]
)
def test_an_insurance_deck_never_shows_the_personal_identity(
    insurance: None, language: str, mode: str, policy: str
) -> None:
    project = insurance_project(
        content_mode=mode,
        presentation_policy_version=policy,
        slide_count=7,
        caption="O beneficiário recebe.",
        caption_en="The beneficiary is paid.",
    )
    page = _deck(project, language)

    assert find_identity(page) == []
    assert _alt_texts(page)
    assert find_identity(" ".join(_alt_texts(page))) == []
    assert "Seguros de Vida" in page
    assert _SENTENCE[language] in page
    assert "@segurosdevida.demo" in page
    assert find_identity(brief_for_project(project).cta_sentence) == []


# Scenario: Insurance CTA
def test_the_scan_would_catch_the_personal_deck() -> None:
    assert find_identity(deck_html("news_analysis", "pt"))


# Scenario: A profile without a website
@pytest.mark.parametrize("layout", _LAYOUTS)
def test_no_website_draws_no_element(
    insurance: None, layout: CtaCenteredStrategy | CtaFollowStrategy
) -> None:
    page = _cta(layout, insurance_project())
    assert "website" not in page
    assert "<svg" not in page
    assert not [line for line in page.splitlines() if not line.strip()]


# Scenario: The project's own creator wins
@pytest.mark.parametrize("layout", _LAYOUTS)
def test_the_projects_own_creator_wins(
    layout: CtaCenteredStrategy | CtaFollowStrategy,
) -> None:
    page = _cta(
        layout,
        CarouselProject(
            topic="t",
            audience="a",
            niche="n",
            creator_name="Ana & Bia",
            creator_handle="ana",
            creator_avatar_url="images/ana.jpg",
        ),
    )
    assert 'src="images/ana.jpg" alt="Ana &amp; Bia"' in page
    assert "@ana" in page
    assert "Pedro" not in page
    assert "marinssolutions.com" in page


# Scenario: Export copies only the profile's avatar
def test_the_personal_photo_is_not_copied_for_another_profile(
    insurance: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    shipped = tmp_path / "shipped"
    shipped.mkdir()
    for name in ("about-pedro.jpg", _MARK):
        (shipped / name).write_text(name)
    monkeypatch.setattr(carousel_export_assets, "_AVATAR_SOURCE_DIRS", (shipped,))
    carousel_export_assets.prepare_carousel_export_assets(tmp_path, insurance_project())
    copied = {file.name: file.read_text() for file in (tmp_path / "images").iterdir()}
    assert copied == {_MARK: _MARK}


# Scenario: Exported images carry no personal metadata
def test_prepared_artwork_drops_the_owners_file_metadata(
    insurance: None, tmp_path: Path
) -> None:
    images = tmp_path / "images"
    images.mkdir()
    artwork = images / "slide_01.jpg"
    exif = Image.Exif()
    exif[_EXIF_ARTIST] = "Pedro Marins"
    Image.new("RGB", (8, 8)).save(artwork, "JPEG", exif=exif)
    assert find_identity(artwork.read_bytes().decode("latin-1"))

    carousel_export_assets.prepare_carousel_export_assets(tmp_path, insurance_project())

    assert find_identity(artwork.read_bytes().decode("latin-1")) == []


# Scenario: The caption line names the project's own handle
def test_the_caption_line_names_the_projects_own_handle() -> None:
    project = CarouselProject(
        topic="t",
        audience="a",
        niche="n",
        presentation_policy_version=_POLICY,
        slide_count=7,
        creator_handle="ana",
        caption="Uma legenda.",
    )
    assert "<strong>ana</strong>" in _deck(project, "pt")


def _use_project(
    monkeypatch: pytest.MonkeyPatch, project: CarouselProject | None
) -> None:
    monkeypatch.setattr(
        final_review_avatar, "load_carousel_project", AsyncMock(return_value=project)
    )


def _policy_project() -> CarouselProject:
    return insurance_project(presentation_policy_version=_POLICY, slide_count=7)


# Scenario: Missing avatar
async def test_the_engine_blocks_a_final_approve_without_the_avatar(
    insurance: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(final_review_avatar, "avatar_source", lambda _asset: None)
    _use_project(monkeypatch, _policy_project())
    service = EditorialWorkflowService(EditorialWorkflowConfig(llm=MagicMock()))
    orchestrator = MagicMock()
    orchestrator.get_state = AsyncMock(return_value={"current_phase": "final_review"})
    service._orchestrator = orchestrator
    session = MagicMock(get=AsyncMock(return_value=None))

    with pytest.raises(MissingAvatarError, match="carousel_avatar_missing"):
        await service.resume_workflow(
            ResumeWorkflowInput(
                project_id="p", action="approve", reviewer_id="u", db=session
            )
        )
    orchestrator.resume.assert_not_called()


# Scenario: Missing avatar
@pytest.mark.parametrize(
    ("action", "phase"), [("revise", "final_review"), ("approve", "content")]
)
async def test_other_reviews_do_not_need_the_avatar(
    insurance: None, monkeypatch: pytest.MonkeyPatch, action: str, phase: str
) -> None:
    _use_project(monkeypatch, _policy_project())
    await ensure_final_review_avatar(MagicMock(), ReviewDecision("p", action, phase))


# Scenario: Missing avatar
async def test_an_uploaded_or_staged_avatar_passes(
    insurance: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(final_review_avatar, "avatar_source", lambda _asset: None)
    decision = ReviewDecision("p", "approve", "final_review")
    uploaded = _policy_project()
    uploaded.creator_avatar_url = "images/logo.png"
    _use_project(monkeypatch, uploaded)
    await ensure_final_review_avatar(MagicMock(), decision)

    staged = _policy_project()
    staged.output_dir = str(tmp_path)
    (tmp_path / "images").mkdir()
    (tmp_path / "images" / "seguros-de-vida-mark.svg").write_text("<svg/>")
    _use_project(monkeypatch, staged)
    await ensure_final_review_avatar(MagicMock(), decision)


# Scenario: The fallback persona is the profile's
async def test_the_persona_name_comes_from_the_deployment(insurance: None) -> None:
    inputs = SqlProjectInputs(MagicMock(), "")
    inputs._acl = MagicMock(resolve_persona_id=AsyncMock(return_value="id"))
    assert await inputs.persona_id() == "id"
    inputs._acl.resolve_persona_id.assert_awaited_once_with("", "Seguros de Vida")
