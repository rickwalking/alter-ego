"""Ask the writer for other words over HTTP.

Gherkin: tests/features/slide_reword_ae0709.feature
"""

from __future__ import annotations

from typing import cast
from unittest.mock import AsyncMock

import pytest
from httpx import Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.api.dependencies.slide_reword import slide_writer
from rag_backend.api.routes.carousels import slide_editor_reword, slide_editor_support
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_DESIGN,
    PHASE_STATUS_IN_PROGRESS,
)
from rag_backend.domain.constants.workflow_state_fields import (
    CLAIM_RULES_FORBIDDEN,
    CLAIM_RULES_SLOP,
    STATE_FIELD_CLAIM_RULES,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models import (
    SlideDraftModel,
    SlideDraftVersionModel,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.slide_editor.public import Writer
from tests.langfuse_trace_fakes import install_trace_collector
from tests.support.new_company import NEW_COMPANY
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor_pages import (
    STUDIOS,
    Json,
    Page,
    Studio,
    companies,
    studio,
    workflow,
)
from tests.support.slide_reword import (
    Script,
    ScriptedWriter,
    as_answer,
    script,
    selecting,
    use_model,
)
from tests.unit.llm_fakes_ae0391 import FakeChat

__all__ = ["companies", "script", "studio", "workflow"]

pytestmark = pytest.mark.integration

_BLOCKED = "a frase vetada"


def _text(page: Page, language: str = "pt", path: str = "heading") -> str:
    texts = cast(dict[str, dict[str, str]], page.slide(3)["texts"])
    return texts[language][path]


async def _ask(page: Page, words: str, **changes: object) -> Response:
    """Ask for other words in the title of slide 3."""
    body: Json = {
        **page.token,
        "slide_index": 3,
        "language": "pt",
        "path": "heading",
        "selection": selecting(_text(page), words),
        "wish": "simpler",
        **changes,
    }
    return await page.client.post(f"{page.url}/reword", json=body, headers=page.headers)


async def _stored_rows() -> int:
    async with get_session_maker()() as session:
        drafts = await session.scalar(select(func.count(SlideDraftModel.revision)))
        kept = await session.scalar(select(func.count(SlideDraftVersionModel.number)))
        return (drafts or 0) + (kept or 0)


def _refusal(answer: Response) -> str:
    assert answer.status_code == 422, answer.text
    return str(answer.json()["detail"]["code"])


# Scenario: Only the selected words change
# Scenario: Nothing changes until it is accepted
# Scenario: A company added later asks its writer
@pytest.mark.parametrize("company", STUDIOS)
async def test_a_suggestion_changes_only_the_words_and_saves_nothing(
    studio: Studio, script: Script, company: str | None
) -> None:
    page, writer = await studio.page(company), script("Outra coisa")
    title = _text(page)
    first = title.split()[0]
    answer = await _ask(page, first)
    assert answer.status_code == 200, answer.text
    changed = f"Outra coisa{title.removeprefix(first)}"
    assert answer.json() == {
        "before": first,
        "after": "Outra coisa",
        "text": changed,
        "other": None,
    }
    assert await _stored_rows() == 0
    before = page.seen
    assert await page.load() == before
    assert len(writer.prompts) == 1

    saved = await page.put({"index": 3, "texts": {"pt": {"heading": changed}}})
    assert saved.status_code == 200, saved.text
    assert _text(page) == changed


# Scenario: A change of one text comes in both languages
async def test_a_change_comes_in_both_languages(
    studio: Studio, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = await studio.page(TEST_COMPANY)
    english = _text(page, "en")
    writer = ScriptedWriter(as_answer("Outra coisa", "Something else"))
    use_model(monkeypatch, writer.model)
    answer = await _ask(page, _text(page))
    assert answer.status_code == 200, answer.text
    assert english in writer.prompts[0]
    assert answer.json()["other"] == {
        "language": "en",
        "before": english,
        "after": "Something else",
        "text": "Something else",
    }


# Scenario: Published texts do not change through the other language
async def test_a_published_text_is_not_suggested(
    studio: Studio, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    async with get_session_maker()() as session:
        project = await session.get(CarouselProjectModel, page.project_id)
        assert project is not None
        project.is_public = True
        project.workflow_status = "approved_for_publish"
        await session.commit()
    monkeypatch.setattr(slide_editor_support, "is_scored", AsyncMock(return_value=True))
    assert (await page.load())["texts_final"] is True
    writer = ScriptedWriter(as_answer("Something else", "Outra coisa"))
    use_model(monkeypatch, writer.model)
    english = _text(page, "en")
    selection = selecting(english, english)
    answer = await _ask(page, _text(page), language="en", selection=selection)
    assert answer.status_code == 200, answer.text
    assert answer.json()["other"] is None
    assert "other_text" not in writer.prompts[0]


# Scenario: A suggestion that breaks a rule is not offered
async def test_a_blocked_phrase_is_not_offered(studio: Studio, script: Script) -> None:
    page = await studio.page(TEST_COMPANY)
    studio.still.states[page.project_id][STATE_FIELD_CLAIM_RULES] = {
        CLAIM_RULES_SLOP: True,
        CLAIM_RULES_FORBIDDEN: [_BLOCKED],
    }
    writer = script(_BLOCKED)
    assert _refusal(await _ask(page, "quem recebe")) == "no_suggestion"
    assert len(writer.prompts) == 3
    assert _BLOCKED in writer.prompts[1]

    script(_BLOCKED, "o beneficiário")
    assert (await _ask(page, "quem recebe")).json()["after"] == "o beneficiário"


# Scenario: The text changed meanwhile
async def test_words_that_moved_and_an_older_draft_are_refused(
    studio: Studio, script: Script
) -> None:
    writer = script("Outra")
    page = await studio.page(TEST_COMPANY)
    moved = {"start": 0, "end": 5, "words": "Antes"}
    assert _refusal(await _ask(page, "Você", selection=moved)) == "words_changed"
    other = await studio.other_person(page, TEST_COMPANY)
    await other.put({"index": 4, "texts": {"pt": {"heading": "Sem nome, vale a lei"}}})
    stale = await _ask(page, "Você")
    assert stale.status_code == 409
    assert stale.json()["detail"] == "slide_draft_changed"
    assert writer.prompts == []


# Scenario: An approved slide is locked for the writer too
async def test_nothing_is_asked_where_nothing_can_change(
    studio: Studio, script: Script
) -> None:
    writer = script("Outra")
    page = await studio.page(TEST_COMPANY)
    assert (await page.put({"index": 3, "approved": True})).status_code == 200
    assert _refusal(await _ask(page, "Você")) == "slide_locked"

    state = studio.still.states[page.project_id]
    state.update(phase_status=PHASE_STATUS_IN_PROGRESS, current_phase=PHASE_DESIGN)
    assert (await _ask(page, "Você")).status_code == 409
    assert writer.prompts == []


# Scenario: A finished carousel asks its writer too
@pytest.mark.parametrize("company", STUDIOS)
async def test_a_finished_carousel_asks_its_writer(
    studio: Studio, script: Script, company: str | None
) -> None:
    page = await studio.page(company, finished=True)
    script("Outra coisa")
    assert page.slide(3)["approved"] is True

    answer = await _ask(page, _text(page).split()[0])

    assert answer.status_code == 200, answer.text
    changed = answer.json()["text"]
    saved = await page.put({"index": 3, "texts": {"pt": {"heading": changed}}})
    assert saved.status_code == 200, saved.text
    assert (_text(page), page.slide(3)["approved"]) == (changed, False)
    assert changed.startswith("Outra coisa ")


# Scenario: No model answers
async def test_a_writer_that_cannot_be_reached_is_named(
    studio: Studio, script: Script, monkeypatch: pytest.MonkeyPatch
) -> None:
    script("Outra")
    page = await studio.page(None)
    use_model(monkeypatch, FakeChat(error=RuntimeError("down")))
    answer = await _ask(page, _text(page))
    assert answer.status_code == 503
    assert answer.json()["detail"] == "writer_unavailable"


async def test_no_connection_is_held_while_the_model_writes(
    studio: Studio, script: Script, monkeypatch: pytest.MonkeyPatch
) -> None:
    script("Outra")
    page = await studio.page(TEST_COMPANY)
    sessions: list[AsyncSession] = []
    held: list[bool] = []

    async def writer_of(db: AsyncSession, *ids: str) -> Writer:
        sessions.append(db)
        assert db.in_transaction()
        return await slide_writer(db, *ids)

    def reply(_prompt: str) -> str:
        held.append(sessions[0].in_transaction())
        return '{"words": "Outra"}'

    monkeypatch.setattr(slide_editor_reword, "slide_writer", writer_of)
    use_model(monkeypatch, FakeChat(reply=reply))
    assert (await _ask(page, "Você")).status_code == 200
    assert held == [False]


async def test_the_writer_works_as_its_studio_asked_and_is_traced(
    studio: Studio, script: Script, monkeypatch: pytest.MonkeyPatch
) -> None:
    writer = script("Outra")
    page = await studio.page(NEW_COMPANY)
    told = {"name": "Bia", "way_of_working": "Frases bem curtas"}
    url = "/api/studio-team/writing"
    saved = await page.client.put(url, json=told, headers=page.headers)
    assert saved.status_code == 200, saved.text
    collector = install_trace_collector(monkeypatch)
    asked = await _ask(page, "Você", wish="other", feedback="como um amigo diria")
    assert asked.status_code == 200, asked.text
    (prompt,) = writer.prompts
    assert "Frases bem curtas" in prompt
    assert "como um amigo diria" in prompt
    assert "<voice>" in prompt
    (trace,) = [t for t in collector.traces if t.name == "workflow_slide_reword"]
    assert trace.metadata["project_id"] == page.project_id
    assert trace.metadata["agent_name"] == "slide_writer"
    assert trace.metadata["content_type"] == "carousel"
    assert trace.metadata["user_id"]


# Scenario: Too many requests
async def test_one_person_asking_too_often_waits_alone(
    studio: Studio, script: Script
) -> None:
    script("Outra")
    page = await studio.page(TEST_COMPANY)
    codes = [(await _ask(page, "Você")).status_code for _ in range(11)]
    assert codes == [200] * 10 + [429]
    colleague = await studio.other_person(page, TEST_COMPANY)
    assert (await _ask(colleague, "Você")).status_code == 200


@pytest.mark.parametrize(
    "changes",
    [
        {"wish": "other"},
        {"wish": "other", "feedback": "   "},
        {"wish": "shorter", "feedback": "mais curto"},
        {"wish": "other", "feedback": "a" * 501},
        {"wish": "louder"},
        {"selection": {"start": 4, "end": 1, "words": "x"}},
        {"language": "fr"},
        {"company": "x"},
    ],
)
async def test_a_request_that_makes_no_sense_is_refused(
    studio: Studio, script: Script, changes: Json
) -> None:
    writer = script("Outra")
    page = await studio.page(TEST_COMPANY)
    assert (await _ask(page, "Você", **changes)).status_code == 422
    assert writer.prompts == []


async def test_people_of_another_studio_cannot_ask(
    studio: Studio, script: Script
) -> None:
    writer = script("Outra")
    page = await studio.page(TEST_COMPANY)
    page.headers = await studio.people(NEW_COMPANY)
    assert (await _ask(page, "Você")).status_code in {403, 404}
    assert writer.prompts == []
