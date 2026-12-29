"""Finish the edited slides: the files of a finished carousel, or the open review.

Gherkin: tests/features/slide_editor_ae0710.feature,
tests/features/edit_after_approval_ae0716.feature,
tests/features/editor_waits_and_states_ae0718.feature,
tests/features/edit_approved_slides_ae0755.feature and
tests/features/law_warning_stays_ae0720.feature
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import select

from rag_backend.api.routes.carousels import (
    republish,
    slide_editor_fit,
    text_review,
)
from rag_backend.application.services.carousel.editorial_finalize import (
    CarouselFinalizeResult,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.database.models.persona_rubric import (
    QualityRubricModel,
)
from rag_backend.modules.autopilot.infrastructure.models import ManualPublishModel
from rag_backend.modules.generation_queue.infrastructure.models import (
    GenerationRunModel,
)
from tests.integration.final_review_support import CRITERION as CLARITY
from tests.support.claim_rules import (
    LAW_WITHOUT_SOURCE,
    insurer_state,
    warnings_of,
)
from tests.support.served_companies import TEST_COMPANY
from tests.support.slide_editor import stored_rows
from tests.support.slide_editor_pages import (
    HEADING,
    STUDIOS,
    Json,
    Page,
    Studio,
    companies,
    studio,
    titled,
    workflow,
)
from tests.support.text_review import StillCheckpoint

__all__ = ["companies", "studio", "workflow"]

pytestmark = pytest.mark.integration

_MADE = CarouselFinalizeResult(completed=True, errors=())
_FAILED = CarouselFinalizeResult(completed=False, errors=("pdf_missing",))


@pytest.fixture
def files(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    """Making the files, without a browser."""
    made = AsyncMock(return_value=_MADE)
    monkeypatch.setattr(republish, "republish_completed_carousel", made)
    return made


async def _project(page: Page) -> CarouselProjectModel:
    async with get_session_maker()() as session:
        found = await session.get(CarouselProjectModel, page.project_id)
        assert found is not None
        return found


async def _queued(page: Page) -> list[Json]:
    own = GenerationRunModel.carousel_project_id == page.project_id
    async with get_session_maker()() as session:
        rows = await session.scalars(select(GenerationRunModel.payload).where(own))
        return [dict(each) for each in rows]


async def _edited(page: Page) -> None:
    """A new title and a larger text on slide 3, with every slide approved."""
    assert (await page.put({"index": 3})).status_code == 200
    larger = {**titled(3), "sizes": {"pt": {"body": 1}}}
    assert (await page.put(larger)).status_code == 200
    await page.approve_all()


@pytest.fixture(autouse=True)
def _every_text_fits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        slide_editor_fit, "overflowing", AsyncMock(return_value=frozenset())
    )


# Scenario: A finished carousel is reopened
# Scenario: A company added later edits its slides
@pytest.mark.parametrize("company", STUDIOS)
async def test_a_finished_carousel_keeps_its_files_until_it_is_finished_again(
    studio: Studio, files: AsyncMock, company: str | None
) -> None:
    page = await studio.page(company, finished=True)
    assert all(each["approved"] for each in cast(list[Json], page.seen["slides"]))
    before = await stored_rows(page.project_id)
    await _edited(page)
    assert await stored_rows(page.project_id) == before
    files.assert_not_awaited()

    done = await page.finish()

    assert done.status_code == 200, done.text
    assert done.json() == {"outcome": "files_made"}
    files.assert_awaited_once()
    after = await stored_rows(page.project_id)
    assert after[2].heading == HEADING
    assert (after[2].extras or {})["text_sizes"] == {"pt": {"body": 1}}
    assert [row for row in after if row.slide_number != 3] == [
        row for row in before if row.slide_number != 3
    ]
    now = await page.load()
    assert (now["changed"], now["files_pending"]) == (False, False)
    assert (await _project(page)).needs_republish_since is None
    listed = await page.client.get(f"{page.url}/versions", headers=page.headers)
    assert listed.json()[0]["kind"] == "finish"
    again = await page.finish()
    assert again.json()["detail"]["code"] == "nothing_to_finish"


# Scenario: The new files cannot be made
async def test_files_that_fail_can_be_made_again(
    studio: Studio, files: AsyncMock
) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    await _edited(page)
    project = await _project(page)
    files.return_value = _FAILED

    assert (await page.finish()).status_code == 422

    failed = await _project(page)
    assert (failed.status, failed.output_dir, failed.artifact_version) == (
        project.status,
        project.output_dir,
        project.artifact_version,
    )
    now = await page.load()
    assert (now["changed"], now["files_pending"]) == (False, True)
    texts = cast(dict[str, Json], page.slide(3)["texts"])
    assert texts["pt"]["heading"] == HEADING

    files.return_value = _MADE
    assert (await page.finish()).json() == {"outcome": "files_made"}
    assert (await page.load())["files_pending"] is False


# Scenario: Finishing before the final approval
# Scenario: A company added later edits its slides
@pytest.mark.parametrize("company", STUDIOS)
async def test_the_review_goes_on_with_the_edited_slides(
    studio: Studio, files: AsyncMock, company: str | None
) -> None:
    page = await studio.page(company)
    await _edited(page)
    version = (await _project(page)).lock_version

    done = await page.finish()

    assert done.status_code == 200, done.text
    assert done.json() == {"outcome": "review_continues"}
    files.assert_not_awaited()
    (run,) = await _queued(page)
    assert run["action"] == "approve"
    feedback = cast(Json, run["structured_feedback"])
    (slide,) = cast(list[dict[str, Json]], feedback["edited_localized_slides"])
    assert (slide["slide_index"], slide["presentation_pt"]["heading"]) == (3, HEADING)
    assert slide["text_sizes"] == {"pt": {"body": 1}}
    assert (await _project(page)).lock_version == version + 1


async def test_a_review_without_a_change_is_just_approved(studio: Studio) -> None:
    page = await studio.page(TEST_COMPANY)
    await page.approve_all()
    assert (await page.finish()).status_code == 200
    (run,) = await _queued(page)
    assert not run.get("structured_feedback")


# Scenario: Finishing with a slide still open
@pytest.mark.parametrize("finished", [False, True])
async def test_an_open_slide_holds_the_finish(
    studio: Studio, files: AsyncMock, *, finished: bool
) -> None:
    page = await studio.page(TEST_COMPANY, finished=finished)
    await page.put(titled(3))
    refused = await page.finish()
    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "slides_not_approved"
    files.assert_not_awaited()
    assert await _queued(page) == []


# Scenario: A resized text that does not fit
@pytest.mark.parametrize("company", STUDIOS)
async def test_a_text_larger_than_its_place_is_not_approved(
    studio: Studio, monkeypatch: pytest.MonkeyPatch, company: str | None
) -> None:
    page = await studio.page(company)
    found = AsyncMock(return_value=frozenset({3, 5}))
    monkeypatch.setattr(slide_editor_fit, "overflowing", found)
    larger = {"index": 3, "approved": True, "sizes": {"pt": {"body": 3}}}

    refused = await page.put(larger)

    assert refused.status_code == 422
    (issue,) = refused.json()["detail"]["issues"]
    assert (issue["code"], issue["slide_index"], issue["locale"]) == (
        "text_too_large_for_slide",
        3,
        "pt",
    )
    assert (await page.put({"index": 4, "approved": True})).status_code == 200


# Gherkin: tests/features/list_slides_fit_ae0790.feature
# Scenario: The editor refuses to approve a slide that does not fit
@pytest.mark.parametrize("company", STUDIOS)
async def test_a_slide_nobody_changed_is_measured_too(
    studio: Studio, monkeypatch: pytest.MonkeyPatch, company: str | None
) -> None:
    page = await studio.page(company)
    found = AsyncMock(return_value=frozenset({2}))
    monkeypatch.setattr(slide_editor_fit, "overflowing", found)
    refused = await page.put({"index": 2, "approved": True})
    assert refused.status_code == 422
    (issue,) = refused.json()["detail"]["issues"]
    assert (issue["code"], issue["slide_index"]) == ("text_too_large_for_slide", 2)


# Scenario: A finished carousel keeps its slides
@pytest.mark.parametrize("company", STUDIOS)
async def test_a_finished_slide_nobody_changed_is_not_measured(
    studio: Studio, monkeypatch: pytest.MonkeyPatch, company: str | None
) -> None:
    page = await studio.page(company, finished=True)
    found = AsyncMock(return_value=frozenset({2}))
    monkeypatch.setattr(slide_editor_fit, "overflowing", found)
    assert (await page.put({"index": 2, "approved": False})).status_code == 200
    assert (await page.put({"index": 2, "approved": True})).status_code == 200
    found.assert_not_awaited()


# Scenario: A word too long for the slide is not approved
@pytest.mark.parametrize("company", STUDIOS)
async def test_a_word_too_long_for_the_slide_is_not_approved(
    studio: Studio, monkeypatch: pytest.MonkeyPatch, company: str | None
) -> None:
    page = await studio.page(company)
    found = AsyncMock(return_value=frozenset({3}))
    monkeypatch.setattr(slide_editor_fit, "overflowing", found)
    refused = await page.put({**titled(3), "approved": True})
    assert refused.status_code == 422
    (issue,) = refused.json()["detail"]["issues"]
    assert (issue["code"], issue["slide_index"]) == ("text_too_large_for_slide", 3)


# Scenario: Files that a text stops name the slide
async def test_files_stopped_by_a_text_name_its_slide(
    studio: Studio, files: AsyncMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    await _edited(page)
    files.side_effect = RuntimeError("export_preflight_failed")
    found = AsyncMock(return_value=frozenset({3}))
    monkeypatch.setattr(slide_editor_fit, "overflowing", found)

    for _attempt in range(2):
        refused = await page.finish()
        assert refused.status_code == 422, refused.text
        detail = refused.json()["detail"]
        assert (detail["code"], detail["slide_index"]) == (
            "text_too_large_for_slide",
            3,
        )
        await page.load()
        assert page.seen["files_pending"] is True


async def _give_approval(page: Page, **values: object) -> None:
    """The carousel has a rubric and the final approval."""
    async with get_session_maker()() as session:
        made = QualityRubricModel(name="QA", criteria=[dict(CLARITY)])
        session.add(made)
        await session.flush()
        project = await session.get(CarouselProjectModel, page.project_id)
        assert project is not None
        project.rubric_id = str(made.id)
        project.workflow_status = "approved_for_publish"
        for name, value in values.items():
            setattr(project, name, value)
        await session.commit()


# Scenario: Finishing in the editor says that an approval is needed
async def test_finishing_with_another_text_needs_an_approval(
    studio: Studio, files: AsyncMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkpoint = StillCheckpoint()
    monkeypatch.setattr(text_review, "checkpoint_reopener", lambda _request: checkpoint)
    page = await studio.page(TEST_COMPANY, finished=True)
    await _give_approval(page)
    await _edited(page)

    done = await page.finish()

    assert done.json() == {"outcome": "approval_needed"}
    files.assert_awaited_once()
    assert checkpoint.asked == [page.project_id]
    project = await _project(page)
    assert (project.workflow_status, project.phase_status) == (
        "draft",
        "awaiting_human",
    )
    assert studio.still.patched[page.project_id]["rubric_scores"] == {}


# Scenario: The warning is still there after finishing
async def test_the_review_after_finishing_still_warns_about_a_law(
    studio: Studio, files: AsyncMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        text_review, "checkpoint_reopener", lambda _request: StillCheckpoint()
    )
    page = await studio.page(TEST_COMPANY, finished=True)
    studio.still.states[page.project_id] = insurer_state()
    await _give_approval(page)
    law = {"index": 7, "texts": {"pt": {"body": LAW_WITHOUT_SOURCE}}}
    assert (await page.put(law)).status_code == 200
    await page.approve_all()

    assert (await page.finish()).json() == {"outcome": "approval_needed"}

    files.assert_awaited_once()
    stored = studio.still.patched[page.project_id]["presentation_validation"]
    assert warnings_of(stored) == [(2, "warning"), (7, "warning")]


# Scenario: The editor says that published texts stay
@pytest.mark.parametrize(
    ("company", "is_public"),
    [(TEST_COMPANY, True), (TEST_COMPANY, False), (None, True)],
)
async def test_the_editor_says_which_texts_are_final(
    studio: Studio, company: str | None, is_public: bool
) -> None:
    page = await studio.page(company, finished=True)
    assert page.seen["texts_final"] is False
    own = cast(dict[str, Json], page.slide(3)["texts"])["pt"]
    await _give_approval(page, is_public=is_public)
    final = company is not None and is_public
    assert (await page.load())["texts_final"] is final
    saved = await page.put(titled(3))
    slides = cast(list[Json], saved.json()["slides"])
    assert [each["index"] for each in slides if each["changed"]] == [3]
    published = cast(dict[str, str], slides[2]["published"])
    assert published == (own if final else {})


# Scenario: A change typed back
async def test_a_slide_typed_back_is_approved_again(studio: Studio) -> None:
    page = await studio.page(None, finished=True)
    first = cast(list[Json], page.seen["slides"])[0]
    own = cast(dict[str, dict[str, str]], first["texts"])["pt"]["heading"]
    changed = await page.put(titled(1))
    assert changed.json()["slides"][0]["approved"] is False
    assert changed.json()["changed"] is True
    back = await page.put(titled(1, own))
    assert back.json()["slides"][0]["approved"] is True
    assert back.json()["changed"] is False


# Scenario: The editor says that a post stays as it is
@pytest.mark.parametrize("post", [None, "ig_post_1"])
async def test_the_editor_says_that_a_post_stays(
    studio: Studio, post: str | None
) -> None:
    page = await studio.page(None, finished=True)
    assert page.seen["on_instagram"] is False
    async with get_session_maker()() as session:
        session.add(
            ManualPublishModel(
                carousel_project_id=page.project_id,
                state="published" if post else "publish_failed",
                ig_post_id=post,
                claimed_at=datetime.now(UTC),
            )
        )
        await session.commit()
    assert (await page.load())["on_instagram"] is (post is not None)


# Scenario: An approval that cannot be taken back keeps the text
async def test_a_published_carousel_keeps_its_text(
    studio: Studio, files: AsyncMock
) -> None:
    page = await studio.page(TEST_COMPANY, finished=True)
    await _give_approval(page, is_public=True)
    await _edited(page)
    before = await stored_rows(page.project_id)
    refused = await page.finish()
    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "carousel_published"
    assert await stored_rows(page.project_id) == before
    files.assert_not_awaited()
    assert (await page.load())["changed"] is True
    record = {
        "slide_index": 3,
        "slide_type": "content",
        "presentation_pt": {"heading": "Outro", "body": "Texto."},
        "presentation_en": {"heading": "Other", "body": "Text."},
    }
    body = {"edited_slides": [record]}
    url = f"/api/carousels/{page.project_id}/slides"
    direct = await page.client.patch(url, json=body, headers=page.headers)
    assert (direct.status_code, direct.json()["detail"]) == (409, "carousel_published")
