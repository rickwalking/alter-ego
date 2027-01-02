"""A company's cover photo over HTTP, through the writing step and into the files.

Gherkin: tests/features/company_cover_choice_ae0815.feature
"""

from __future__ import annotations

import json
import os
import time
from collections.abc import Iterator
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from typing import cast
from unittest.mock import AsyncMock

import pytest
from httpx import AsyncClient, Response
from PIL import Image
from sqlalchemy import select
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
from rag_backend.application.services.carousel.workflow_state import (
    CarouselWorkflowState,
)
from rag_backend.domain.constants.visual_templates import FAMILY_TEMPLATES
from rag_backend.domain.models.slide_look import chosen_file
from rag_backend.infrastructure.cache.ai_response_cache import get_ai_response_cache
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.external.playwright_export import (
    PlaywrightExportService,
)
from rag_backend.modules.business_profile import (
    CoverPhoto,
    company_chosen,
    stamp_chosen_profile,
)
from tests.integration.test_real_photos_ae0765 import (
    CREDIT,
    TITLE,
    StillLibrary,
    library,
)
from tests.support.company_deck import company_slides
from tests.support.company_users import admin_headers, company_user, signed_in
from tests.support.etiqueta_deck import (
    MARK,
    PUBLIC,
    export_configs,
    export_deck,
    page_for,
)
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY, serve_companies
from tests.support.slide_editor import new_project
from tests.support.slide_editor_pages import Json, companies
from tests.unit.llm_fakes_ae0391 import FakeChat

__all__ = ["companies", "library"]

pytestmark = pytest.mark.integration

_URL = "/api/carousels"
_DESK = f"{_URL}/new-cover/editor"
_UPLOAD = f"{_DESK}/picture-choices/upload"
_BODY = {
    "topic": "Quem recebe",
    "audience": "Adultos",
    "niche": "Seguros",
    "content_mode": "educational",
}
_RED = (220, 20, 20)
_PICTURE = "a" * 32 + ".jpg"
_YES = {"rights_known": "true"}


def _photo(color: tuple[int, int, int] = _RED) -> bytes:
    written = BytesIO()
    Image.new("RGB", (800, 1000), color).save(written, "JPEG")
    return written.getvalue()


@pytest.fixture(autouse=True)
def output(
    companies: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Path]:
    """A folder of this test for every carousel."""
    del companies
    monkeypatch.setenv("CAROUSEL_OUTPUT_DIR", str(tmp_path / "carousels"))
    get_settings.cache_clear()
    yield tmp_path / "carousels"
    monkeypatch.undo()
    get_settings.cache_clear()


async def _send(
    client: AsyncClient, headers: dict[str, str], content: bytes, data: Json
) -> Response:
    files = {"file": ("ana.jpg", content, "image/jpeg")}
    return await client.post(_UPLOAD, files=files, data=data, headers=headers)


async def _create(
    client: AsyncClient, headers: dict[str, str], **body: object
) -> Response:
    return await client.post(_URL, json={**_BODY, **body}, headers=headers)


async def _rows() -> list[CarouselProjectModel]:
    async with get_session_maker()() as session:
        return list(await session.scalars(select(CarouselProjectModel)))


def _pictures(folder: Path) -> list[Path]:
    return [each for each in folder.rglob("*") if each.is_file()]


# Scenario: A photo of a person
@pytest.mark.parametrize("company", [TEST_COMPANY, NEW_COMPANY])
async def test_a_photo_of_a_person(
    client: AsyncClient, output: Path, company: str
) -> None:
    headers = signed_in(await company_user(company))
    sent = await _send(client, headers, _photo(), _YES)
    assert sent.status_code == 200, sent.text
    kept = sent.json()
    assert kept["small"].startswith("data:image/webp;base64,")
    assert kept["credit"] is None
    made = await _create(client, headers, cover=kept["picture"])
    assert made.status_code == 201, made.text
    (row,) = await _rows()
    assert row.output_dir == str((output / str(row.id)).resolve())
    assert (Path(str(row.output_dir)) / chosen_file(kept["picture"])).is_file()
    snapshot = json.dumps(row.business_profile_snapshot)
    assert f'"cover": {{"picture": "{kept["picture"]}"}}' in snapshot


# Scenario: A photo of the free libraries
async def test_a_photo_of_the_libraries(
    client: AsyncClient, library: StillLibrary
) -> None:
    headers = signed_in(await company_user(TEST_COMPANY))
    found = await client.get(f"{_DESK}/photos", params={"name": "Ada"}, headers=headers)
    assert found.status_code == 200, found.text
    assert found.json()["asks_for_rights"] is True
    (photo,) = found.json()["photos"]
    assert photo["title"] == TITLE
    body = {"title": TITLE, "rights_known": True}
    taken = await client.post(f"{_DESK}/photos", json=body, headers=headers)
    assert taken.status_code == 200, taken.text
    assert taken.json()["credit"] == CREDIT.model_dump()
    made = await _create(client, headers, cover=taken.json()["picture"])
    assert made.status_code == 201, made.text
    (row,) = await _rows()
    copy = Path(str(row.output_dir)) / chosen_file(taken.json()["picture"])
    assert json.loads(copy.with_suffix(".json").read_bytes()) == CREDIT.model_dump()
    assert CREDIT.author in json.dumps(row.business_profile_snapshot)


# Scenario: Nobody answers for the photo
# Scenario: A file that is no picture
async def test_what_is_refused_is_not_kept(
    client: AsyncClient, library: StillLibrary, output: Path
) -> None:
    del library
    headers = signed_in(await company_user(TEST_COMPANY))
    code = "rights_not_confirmed"
    for data in ({}, {"rights_known": "false"}):
        sent = await _send(client, headers, _photo(), data)
        assert (sent.status_code, sent.json()["detail"]["code"]) == (422, code)
    taken = await client.post(f"{_DESK}/photos", json={"title": TITLE}, headers=headers)
    assert (taken.status_code, taken.json()["detail"]["code"]) == (422, code)
    wrong = await _send(client, headers, b"<svg/>", _YES)
    assert wrong.status_code == 400
    assert _pictures(output) == []


# Scenario: A company without a choice
async def test_no_choice_is_stored_as_before(client: AsyncClient, output: Path) -> None:
    headers = signed_in(await company_user(TEST_COMPANY))
    for more in ({}, {"cover": None}):
        made = await _create(client, headers, **more)
        assert made.status_code == 201, made.text
    first, second = await _rows()
    assert "'cover'" not in str(first.business_profile_snapshot)
    assert first.business_profile_snapshot == second.business_profile_snapshot
    assert first.output_dir is second.output_dir is None
    assert not output.exists()


# Scenario: The personal studio has no such choice
async def test_the_personal_studio_is_refused(
    client: AsyncClient, library: StillLibrary, output: Path
) -> None:
    del library
    headers = await admin_headers()
    body = {"title": TITLE, "rights_known": True}
    for answer in (
        await _send(client, headers, _photo(), _YES),
        await client.get(f"{_DESK}/photos", params={"name": "Ada"}, headers=headers),
        await client.post(f"{_DESK}/photos", json=body, headers=headers),
        await _create(client, headers, cover=_PICTURE),
    ):
        assert answer.status_code == 422, answer.text
        assert answer.json()["detail"] == "cover_not_a_choice_in_this_studio"
    assert await _rows() == []
    assert not output.exists()


async def test_nobody_gets_in_without_signing_in(client: AsyncClient) -> None:
    client.headers.pop("Authorization")
    sent = await _send(client, {}, _photo(), _YES)
    assert sent.status_code == 401, sent.text
    assert (await client.get(f"{_DESK}/photos?name=Ada")).status_code == 401


# Scenario: The photo of another company
# Scenario: A photo that is no longer kept
async def test_only_what_the_company_keeps(client: AsyncClient, output: Path) -> None:
    mine = signed_in(await company_user(TEST_COMPANY))
    other = signed_in(await company_user(NEW_COMPANY))
    kept = (await _send(client, mine, _photo(), _YES)).json()["picture"]
    unknown = await _create(client, other, cover=_PICTURE)
    foreign = await _create(client, other, cover=kept)
    assert foreign.status_code == unknown.status_code == 422
    assert foreign.json() == unknown.json()
    assert foreign.json()["detail"] == "cover_picture_gone"
    bad = await _create(client, other, cover=f"../{kept}")
    assert bad.status_code == 422

    (file,) = _pictures(output)
    yesterday = time.time() - 25 * 60 * 60
    os.utime(file, (yesterday, yesterday))
    await _send(client, mine, _photo((9, 9, 90)), _YES)
    late = await _create(client, mine, cover=kept)
    assert late.json()["detail"] == "cover_picture_gone"
    assert await _rows() == []


def _reply(prompt: str) -> str:
    """What each step of the writing can read."""
    if "Score how well the content" in prompt:
        return json.dumps({"overall": 82})
    if "slides_en" in prompt:
        return json.dumps({"slides_en": []})
    if "long_form_notes é OBRIGATÓRIO" in prompt:
        return json.dumps({
            "draft_text": "Confira o nome na apólice.",
            "long_form_notes": "Notas do slide.",
        })
    if "candidates" in prompt:
        return json.dumps({"candidates": [{"text": "Quem recebe o seguro?"}]})
    if "key_points" in prompt:
        return json.dumps([
            {
                "slide_index": number,
                "title": f"Regra {number}",
                "key_points": ["Confira o nome"],
                "citation": {"source_id": "S1", "label": "Lei 15.040/2024"},
                "visual": {"object": "sheet", "labels": [{"pt": "Bia", "en": "Bia"}]},
            }
            for number in range(1, 9)
        ])
    return "Confira o nome na apólice."


def _runner(session: AsyncSession) -> PhaseArtifactRunner:
    llm = FakeChat(reply=_reply)
    source = {
        "content": "O beneficiário recebe o capital.",
        "title": "Guia",
        "url": "https://www.example.org/guia",
    }
    return PhaseArtifactRunner(
        PhaseArtifactRunnerConfig(
            outline_agent=OutlineAgent(llm),
            content_agent=ContentDraftAgent(llm),
            llm=llm,
            db=session,
            workflow_input=EditorialWorkflowStartInput(
                topic="Quem recebe",
                audience="Adultos",
                brief="Explicar",
                sources=[source],
                persona=None,
            ),
            gate_repair_tracing=dict,
            draft_concurrency=1,
        )
    )


def _covers(slides: object) -> list[str | None]:
    return [
        cast(Json, each.get("look") or {}).get("backdrop", {}).get("picture")
        for each in cast(list[Json], slides)
    ]


# Scenario: The first slide shows the photo
# Scenario: The texts are written again
# Scenario: The person changes the cover in the editor
async def test_the_texts_are_written_with_the_photo(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(phase_artifact_runner, "OpenAIEmbeddings", AsyncMock)
    get_ai_response_cache().clear()
    project = new_project(TEST_COMPANY)
    with company_chosen(TEST_COMPANY):
        cover = CoverPhoto(picture=_PICTURE, credit=CREDIT)
        stamp_chosen_profile(project, None, cover)
    repo = PostgresCarouselRepository(session=db_session)
    await repo.create_project(project)
    assert brief_for_project(project).policy.slide_count == 8
    runner = _runner(db_session)
    state: CarouselWorkflowState = {
        "project_id": str(project.id),
        "current_phase": "outline",
    }
    state = {**state, **await runner.ensure_for_phase(state)}
    state = {**state, "current_phase": "content"}
    state = {**state, **await runner.ensure_for_phase(state)}
    shown = [_PICTURE, *[None] * 7]
    assert _covers(state["localized_slides"]) == shown
    assert _covers(state["slide_drafts"]) == shown
    rows = await repo.get_slides_by_project(project.id)
    assert _covers([row.extras or {} for row in rows]) == shown

    again = {**state, "slide_drafts": []}
    again = {**again, **await runner.ensure_for_phase(again)}
    assert _covers(again["localized_slides"]) == shown

    bare = [{k: v for k, v in e.items() if k != "look"} for e in again["slide_drafts"]]
    for drafts in (bare, []):
        seen = [
            {k: v for k, v in each.items() if k != "look"}
            for each in again["localized_slides"]
        ]
        taken_off = {**again, "slide_drafts": drafts, "localized_slides": seen}
        written = await runner.ensure_for_phase(taken_off)
        assert _covers(written["localized_slides"]) == [None] * 8
    rows = await repo.get_slides_by_project(project.id)
    assert _covers([row.extras or {} for row in rows]) == [None] * 8


# Scenario: Every design shows the photo
@pytest.mark.parametrize("family", [None, *sorted(FAMILY_TEMPLATES)])
async def test_every_design_shows_the_photo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, family: str | None
) -> None:
    serve_companies(monkeypatch)
    photo = tmp_path / chosen_file(_PICTURE)
    photo.parent.mkdir(parents=True)
    photo.write_bytes(_photo())
    (tmp_path / "images" / MARK).write_bytes((PUBLIC / MARK).read_bytes())
    project = new_project(
        TEST_COMPANY, visual_template=family, output_dir=str(tmp_path)
    )
    look = {"backdrop": {"picture": _PICTURE, "credit": CREDIT.model_dump()}}
    first, *others = company_slides()
    page = page_for(project, [replace(first, look=look), *others], "pt")
    assert page.count("Ana &lt;Reis&gt;") == 1
    if family is None:
        files = await export_deck(page, tmp_path)
    else:
        config = (await export_configs(project, tmp_path))[0]
        files = await PlaywrightExportService.export_slides(page, str(tmp_path), config)
    with Image.open(files[0]) as cover:
        seen = cover.convert("RGB").resize((54, 68)).tobytes()
    pixels = list(zip(seen[::3], seen[1::3], seen[2::3], strict=True))
    red = [r for r, g, b in pixels if r > 2.5 * max(g, b, 8)]
    assert len(red) > len(pixels) / 10
