"""A text edit or a repair of a finished carousel changes only the text it was given.

Gherkin: tests/features/slide_edit_keeps_notes_ae0699.feature

The carousel is the valid one of the owner-autofix tests, written through the real
persist path, with longer notes and an image prompt on every slide. Edits go through
the real slide-edit service and repairs through the real repair service, on a SQLite
session that commits. The ``no_outbox_relay`` fixture keeps the outbox relay away.
"""

from __future__ import annotations

import copy
from collections.abc import AsyncIterator
from typing import cast

import pytest
import pytest_asyncio
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from rag_backend.application.services.carousel.carousel_repair_projection import (
    localized_from_slides,
)
from rag_backend.application.services.carousel.carousel_repair_service import (
    CarouselRepairDeps,
    CarouselRepairService,
    RepairCarouselCommand,
    RepairResult,
)
from rag_backend.application.services.carousel.carousel_slide_edit_service import (
    CarouselSlideEditDeps,
    CarouselSlideEditService,
    SlideEditCommand,
    SlideEditResult,
)
from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowService,
)
from rag_backend.application.services.carousel.types import (
    english_body,
    slides_data_for_language,
    unpack_extras,
)
from rag_backend.domain.constants.carousel_repair import REPAIR_STATUS_REPAIRED
from rag_backend.domain.constants.carousel_workflow import PHASE_STATUS_APPROVED
from rag_backend.domain.models.carousel import CarouselSlide
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.models.carousel import (
    CarouselProjectModel,
    CarouselSlideModel,
)
from rag_backend.modules.editorial.public import CarouselProjectWriteOwner
from tests.support.text_review import text_review
from tests.unit.application.owner_autofix_fixtures_ae0367 import (
    LOCK_VERSION,
    V3,
    rows,
    seed_carousel,
)

pytestmark = [
    pytest.mark.unit,
    pytest.mark.asyncio,
    pytest.mark.usefixtures("no_outbox_relay"),
]

_NOTES_PT = "Notas longas em português sobre o slide."
_NOTES_EN = "Longer notes in English about the slide."
_PROMPT = "A quiet desk at dawn, wide shot"
_NEW_HEADING = "Um título novo e curto"
_PT_BODY = "Teste o modelo hoje com os seus próprios prompts."
_SCAFFOLD_BODY = (
    "## PT\n**Heading:** O Argon na prática\n**Body:** O Argon resiste a ataques "
    "indiretos hoje.\n## EN\n**Heading:** Argon in practice\n**Body:** x."
)
_CARDS = "features"
_CONTENT = 3
_OTHER_CONTENT = 4
_INTRO = 1


class _Workflow:
    """Checkpoint double that keeps what the services write."""

    def __init__(self) -> None:
        self.written: dict[str, object] = {}

    async def get_workflow_state(self, project_id: str) -> None:
        """These carousels have no workflow state."""

    async def patch_parked_checkpoint(
        self, project_id: str, values: dict[str, object]
    ) -> bool:
        del project_id
        self.written = values
        return True


@pytest_asyncio.fixture
async def db(test_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """A session whose commits and rollbacks are real; its rows are removed after."""
    factory = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with factory() as session:
        yield session
    async with factory() as session:
        await session.execute(delete(CarouselSlideModel))
        await session.execute(delete(CarouselProjectModel))
        await session.commit()


@pytest_asyncio.fixture
async def project_id(db: AsyncSession) -> str:
    """A valid finished carousel with notes and an image prompt on every slide."""
    project = await seed_carousel(db)
    for slide in await rows(db, project):
        extras = dict(slide.extras or {})
        translation = _translation(slide)
        translation["long_form_notes"] = _NOTES_EN
        extras.update(
            long_form_notes=_NOTES_PT, image_prompt=_PROMPT, translation_en=translation
        )
        slide.extras = extras
        await PostgresCarouselRepository(db).update_slide(slide)
    return project


def _translation(slide: CarouselSlide) -> dict[str, object]:
    raw = (slide.extras or {}).get("translation_en")
    return dict(raw) if isinstance(raw, dict) else {}


async def _slide(db: AsyncSession, project_id: str, number: int) -> CarouselSlide:
    return next(s for s in await rows(db, project_id) if s.slide_number == number)


async def _stored(
    db: AsyncSession, project_id: str
) -> dict[int, tuple[str, str, dict[str, object]]]:
    db.expire_all()
    return {
        slide.slide_number: (
            slide.heading,
            slide.body,
            copy.deepcopy(dict(slide.extras or {})),
        )
        for slide in await rows(db, project_id)
    }


async def _store_english(
    db: AsyncSession, slide: CarouselSlide, changes: dict[str, object]
) -> None:
    slide.extras = {
        **(slide.extras or {}),
        "translation_en": {**_translation(slide), **changes},
    }
    await PostgresCarouselRepository(db).update_slide(slide)


async def _payload(
    db: AsyncSession, project_id: str, number: int
) -> dict[str, dict[str, object]]:
    """The slide as the editor receives it: what an owner's save starts from."""
    record = localized_from_slides([await _slide(db, project_id, number)])[0]
    return cast(dict[str, dict[str, object]], copy.deepcopy(record))


async def _edit(
    db: AsyncSession, project_id: str, *edited: dict[str, dict[str, object]]
) -> tuple[SlideEditResult, _Workflow]:
    workflow = _Workflow()
    service = CarouselSlideEditService(
        CarouselSlideEditDeps(
            db=db,
            workflow_service=cast(EditorialWorkflowService, workflow),
            repo=PostgresCarouselRepository(db),
            text_review=text_review(db),
        )
    )
    command = SlideEditCommand(
        project_id=project_id,
        phase_status=PHASE_STATUS_APPROVED,
        lock_version=LOCK_VERSION,
        policy_version=V3,
        actor_user_id="owner",
        edited_slides=[cast(dict[str, object], slide) for slide in edited],
    )
    return await service.edit(command), workflow


async def _repair(db: AsyncSession, project_id: str) -> RepairResult:
    service = CarouselRepairService(
        CarouselRepairDeps(
            db=db,
            workflow_service=cast(EditorialWorkflowService, _Workflow()),
            repo=PostgresCarouselRepository(db),
            text_review=text_review(db),
        )
    )
    return await service.repair(
        RepairCarouselCommand(
            project_id=project_id,
            status="completed",
            phase_status=PHASE_STATUS_APPROVED,
            lock_version=LOCK_VERSION,
            policy_version=V3,
            actor_user_id="owner",
        )
    )


def _codes(result: SlideEditResult) -> set[tuple[int, str]]:
    violations = cast(list[dict[str, object]], result.report["violations"])
    return {(cast(int, v["slide_index"]), str(v["code"])) for v in violations}


# Scenario: An edited slide keeps its notes and image prompt
# Scenario: A slide without a changed text is not rewritten
async def test_only_the_new_heading_is_written(
    db: AsyncSession, project_id: str
) -> None:
    before = await _stored(db, project_id)
    edited = await _payload(db, project_id, _CONTENT)
    edited["presentation_pt"]["heading"] = _NEW_HEADING

    result, _ = await _edit(db, project_id, edited)

    assert result.updated_slides == (_CONTENT,)
    assert result.report["blocking"] is False
    _, body, extras = before[_CONTENT]
    assert extras["long_form_notes"] == _NOTES_PT
    assert await _stored(db, project_id) == {
        **before,
        _CONTENT: (_NEW_HEADING, body, extras),
    }


# Scenario: An edited slide keeps its notes and image prompt
async def test_an_english_edit_keeps_the_rest_of_the_translation(
    db: AsyncSession, project_id: str
) -> None:
    heading, body, extras = (await _stored(db, project_id))[_CONTENT]
    edited = await _payload(db, project_id, _CONTENT)
    edited["presentation_en"].update(heading="A new heading", body="A new body.")

    await _edit(db, project_id, edited)

    translation = cast(dict[str, object], extras["translation_en"])
    translation.update(heading="A new heading", body="A new body.")
    assert translation["long_form_notes"] == _NOTES_EN
    assert (await _stored(db, project_id))[_CONTENT] == (heading, body, extras)


# Scenario: Saving the same text again rewrites no slide
async def test_the_same_text_rewrites_no_slide(
    db: AsyncSession, project_id: str
) -> None:
    before = await _stored(db, project_id)
    edited = [await _payload(db, project_id, number) for number in before]

    result, _ = await _edit(db, project_id, *edited)

    assert result.updated_slides == ()
    assert await _stored(db, project_id) == before


# Scenario: A repair keeps the notes and image prompt
async def test_a_repair_changes_only_the_broken_body(
    db: AsyncSession, project_id: str
) -> None:
    slide = await _slide(db, project_id, _CONTENT)
    slide.body = _SCAFFOLD_BODY
    await PostgresCarouselRepository(db).update_slide(slide)
    before = await _stored(db, project_id)

    result = await _repair(db, project_id)

    after = await _stored(db, project_id)
    assert result.status == REPAIR_STATUS_REPAIRED
    assert after[_CONTENT][1] == "O Argon resiste a ataques indiretos hoje."
    assert after == {
        **before,
        _CONTENT: (before[_CONTENT][0], after[_CONTENT][1], before[_CONTENT][2]),
    }


# Scenario: Cards removed in an edit are removed
@pytest.mark.parametrize("empty", [None, []])
async def test_removed_cards_are_gone_in_both_languages(
    db: AsyncSession, project_id: str, empty: list[object] | None
) -> None:
    slide = await _slide(db, project_id, _CONTENT)
    await _store_english(db, slide, {"content_kind": _CARDS})
    edited = await _payload(db, project_id, _CONTENT)
    for locale in ("presentation_pt", "presentation_en"):
        del edited[locale][_CARDS]
        if empty is not None:
            edited[locale][_CARDS] = empty

    await _edit(db, project_id, edited)

    extras = (await _stored(db, project_id))[_CONTENT][2]
    translation = cast(dict[str, object], extras.pop("translation_en"))
    assert extras == {"long_form_notes": _NOTES_PT, "image_prompt": _PROMPT}
    assert set(translation) == {"heading", "body", "long_form_notes"}


# Scenario: Cards removed in one language stay in the other
async def test_cards_removed_in_english_stay_in_portuguese(
    db: AsyncSession, project_id: str
) -> None:
    before = (await _stored(db, project_id))[_CONTENT][2]
    edited = await _payload(db, project_id, _CONTENT)
    del edited["presentation_en"][_CARDS]

    result, _ = await _edit(db, project_id, edited)

    extras = (await _stored(db, project_id))[_CONTENT][2]
    assert extras[_CARDS] == before[_CARDS]
    assert _CARDS not in cast(dict[str, object], extras["translation_en"])
    assert (_CONTENT, "translation_shape_mismatch") in _codes(result)


# Scenario: An empty English body beside cards stays empty
async def test_an_empty_english_body_beside_cards_stays_empty(
    db: AsyncSession, project_id: str
) -> None:
    await _store_english(db, await _slide(db, project_id, _CONTENT), {"body": ""})
    before = (await _stored(db, project_id))[_CONTENT]
    edited = await _payload(db, project_id, _OTHER_CONTENT)
    edited["presentation_pt"]["heading"] = _NEW_HEADING

    result, workflow = await _edit(db, project_id, edited)

    violations = cast(list[dict[str, object]], result.report["violations"])
    held = [
        (each["code"], each["slide_index"])
        for each in violations
        if each["severity"] == "blocker"
    ]
    assert held == [("translation_missing", _CONTENT)]
    assert workflow.written["presentation_validation"] == result.report
    parked = cast(
        list[dict[str, dict[str, object]]], workflow.written["localized_slides"]
    )
    assert parked[_CONTENT - 1]["presentation_en"]["body"] == ""
    assert (await _stored(db, project_id))[_CONTENT] == before
    slide = await _slide(db, project_id, _CONTENT)
    shown = slides_data_for_language([unpack_extras(slide)], "en")[0]
    assert slide.body != ""
    assert shown.body == ""


# Scenario: A missing English body without cards is still reported
async def test_a_missing_english_body_is_reported_and_not_filled(
    db: AsyncSession, project_id: str
) -> None:
    await _store_english(db, await _slide(db, project_id, _INTRO), {"body": ""})
    edited = await _payload(db, project_id, _INTRO)
    edited["presentation_pt"]["heading"] = _NEW_HEADING

    result, _ = await _edit(db, project_id, edited)

    assert result.report["blocking"] is True
    assert (_INTRO, "translation_not_english") in _codes(result)
    slide = await _slide(db, project_id, _INTRO)
    assert slide.heading == _NEW_HEADING
    assert _translation(slide)["body"] == ""


# Scenario: Portuguese text in the English body is still reported
async def test_portuguese_text_in_the_english_body_is_reported(
    db: AsyncSession, project_id: str
) -> None:
    edited = await _payload(db, project_id, _CONTENT)
    edited["presentation_en"]["body"] = _PT_BODY

    result, _ = await _edit(db, project_id, edited)

    assert result.report["blocking"] is True
    assert (_CONTENT, "translation_not_english") in _codes(result)


# Scenario: A failed save leaves the slides as they were
@pytest.mark.parametrize("how", ["edit", "repair"])
async def test_a_failed_save_leaves_the_slides_as_they_were(
    db: AsyncSession, project_id: str, how: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    slide = await _slide(db, project_id, _CONTENT)
    slide.body = _SCAFFOLD_BODY
    await PostgresCarouselRepository(db).update_slide(slide)
    before = await _stored(db, project_id)
    edited = [await _payload(db, project_id, number) for number in (_CONTENT, _INTRO)]
    for payload in edited:
        payload["presentation_pt"]["heading"] = _NEW_HEADING

    async def _fail(*_args: object) -> None:
        raise RuntimeError("database down")

    monkeypatch.setattr(CarouselProjectWriteOwner, "mark_needs_republish", _fail)
    monkeypatch.setattr(CarouselRepairService, "_emit_audit", _fail)
    with pytest.raises(RuntimeError, match="database down"):
        if how == "edit":
            await _edit(db, project_id, *edited)
        else:
            await _repair(db, project_id)
    await db.rollback()

    assert await _stored(db, project_id) == before
    project = await db.scalar(
        select(CarouselProjectModel).where(CarouselProjectModel.id == project_id)
    )
    assert project is not None
    assert project.needs_republish_since is None
    assert project.lock_version == LOCK_VERSION


# Scenario: An empty English body beside cards stays empty
# Scenario: A missing English body without cards is still reported
@pytest.mark.parametrize(
    ("translation", "expected"),
    [
        ({"body": "Text.", _CARDS: [{"title": "A"}]}, "Text."),
        ({"body": "", _CARDS: [{"title": "A"}]}, ""),
        ({"body": "", "stats": [{"value": "1"}]}, ""),
        ({"body": "", "insight": {"body": "A"}}, ""),
        ({"body": "", "summary_points": [{"title": "A"}]}, ""),
        ({"body": "", _CARDS: []}, _PT_BODY),
        ({"body": "", "tldr_strip": "Short."}, _PT_BODY),
        ({_CARDS: [{"title": "A"}]}, _PT_BODY),
        ({}, _PT_BODY),
    ],
)
async def test_the_portuguese_body_stands_in_only_without_english_cards(
    translation: dict[str, object], expected: str
) -> None:
    assert english_body(translation, _PT_BODY) == expected
