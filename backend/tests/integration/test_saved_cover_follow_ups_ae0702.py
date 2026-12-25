"""Saved covers: giving up with a reason, the company of a cover, the old review.

Gherkin: tests/features/saved_covers_follow_ups_ae0702.feature. The database, the
library and the picture files are real; the image service and the render are stubbed.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from structlog.testing import capture_logs

from rag_backend.application.services.carousel.cover_generation import (
    CoverGenerationRun,
    StartCoverGeneration,
)
from rag_backend.domain.models import UserRole
from rag_backend.domain.models.cover_generation import (
    CoverEditJob,
    CoverGenerationStatus,
)
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.modules.autopilot.application.owner_actions import (
    OwnerActionService,
)
from rag_backend.modules.autopilot.application.runner import (
    AutopilotRunner,
    RunnerDependencies,
)
from rag_backend.modules.autopilot.cover_constants import ANSWER_REVIEW_REPLACED
from rag_backend.modules.autopilot.domain.gate import GateSnapshot, OwnerReadyNotice
from rag_backend.modules.autopilot.domain.models import AutopilotRunState
from rag_backend.modules.autopilot.domain.notice_log import NoticeLog, ReviewRecord
from rag_backend.modules.autopilot.domain.saved_cover import cover_token
from rag_backend.modules.autopilot.infrastructure.cover_images import (
    EditorialCoverSwitcher,
)
from rag_backend.modules.autopilot.infrastructure.saved_covers import (
    EditorialSavedCovers,
)
from rag_backend.modules.editorial.infrastructure import saved_cover_fallback
from rag_backend.modules.editorial.infrastructure.carousel_cover_generation import (
    CoverRunWiring,
    EditorialCoverResults,
    cover_generation_runner,
    cover_generation_service,
    utc_now,
)
from rag_backend.modules.editorial.public import use_least_used_cover
from tests.integration.conftest import auth_headers_for, create_test_user
from tests.integration.cover_generation_support import (
    PROMPT,
    cover_png,
    generation_rows,
    install_renders,
    role_cover_assets,
)
from tests.integration.hook_photo_support import hook_photo_id
from tests.integration.saved_cover_support import (
    CoverSeed,
    asset_row,
    carousel,
    new_carousel,
    save_cover,
)
from tests.support.served_companies import TEST_COMPANY
from tests.unit.modules.autopilot import test_owner_actions as actions
from tests.unit.modules.autopilot.project_inputs_fake import FakeProjectInputs
from tests.unit.modules.autopilot.test_autopilot_runner import _Recovery
from tests.unit.modules.autopilot.test_cover_flow_ae0418 import _Offers

pytestmark = pytest.mark.integration

_OLD_MESSAGE = 9
_NEW_MESSAGE = 20
_LONGEST_WAIT_SECONDS = 3


@pytest.fixture
async def owner(client: AsyncClient, asset_dirs: Path) -> str:
    del asset_dirs
    user = await create_test_user("owner@integration.test", UserRole.ADMIN)
    client.headers.update(auth_headers_for(user))
    return str(user.id)


@pytest.fixture
def pauses(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """The waits between the tries, which return at once."""
    waited: list[float] = []

    async def _sleep(seconds: float) -> None:
        waited.append(seconds)

    monkeypatch.setattr(saved_cover_fallback, "sleep", _sleep)
    return waited


async def _reason(project_id: str) -> tuple[UUID | None, list[object]]:
    """The cover the carousel took, and the reasons in the log."""
    with capture_logs() as logs:
        taken = await use_least_used_cover(get_session_maker(), project_id)
    return taken, [
        entry["reason"] for entry in logs if entry["event"] == "saved_cover_fallback"
    ]


# Scenario: The autopilot gives up and says why
async def test_conflicts_wait_a_little_and_are_logged(
    owner: str, pauses: list[float], monkeypatch: pytest.MonkeyPatch
) -> None:
    await save_cover(CoverSeed(owner_id=owner, color=1))
    project_id = await new_carousel(owner)

    async def _conflict(_session: object, _choice: object) -> str:
        return "conflict"

    monkeypatch.setattr(saved_cover_fallback, "store_cover_if_unchanged", _conflict)

    assert await _reason(project_id) == (None, ["conflict"])
    assert len(pauses) == 2
    assert all(seconds > 0 for seconds in pauses)
    assert sum(pauses) <= _LONGEST_WAIT_SECONDS


# Scenario: The autopilot gives up and says why
@pytest.mark.parametrize(
    ("values", "reason"),
    [
        ({"status": "completed"}, "carousel_completed"),
        ({"status": "failed"}, "carousel_failed"),
        ({"phase_status": "in_progress"}, "run_in_progress"),
        (
            {
                "slide_cover": {
                    "asset_id": str(uuid4()),
                    "kind": "ai_image",
                    "staged_path": "c.webp",
                }
            },
            "owner_cover",
        ),
        ({}, "no_saved_cover"),
    ],
)
async def test_a_refusal_is_logged_without_waiting(
    owner: str, pauses: list[float], values: dict[str, object], reason: str
) -> None:
    project_id = await new_carousel(owner, **values)

    assert await _reason(project_id) == (None, [reason])
    assert await _reason(str(uuid4())) == (None, ["no_project"])
    assert pauses == []


# Scenario: The autopilot gives up and says why
async def test_a_cover_that_is_used_logs_no_reason(
    owner: str, pauses: list[float]
) -> None:
    cover = await save_cover(CoverSeed(owner_id=owner, color=1))
    project_id = await new_carousel(owner)

    assert await _reason(project_id) == (UUID(cover), [])
    assert pauses == []


async def _delete_carousel(project_id: str) -> None:
    async with get_session_maker()() as session:
        await session.execute(
            delete(CarouselProjectModel).where(CarouselProjectModel.id == project_id)
        )
        await session.commit()


@dataclass
class _SlowEditor:
    """The image service; the carousel may be deleted while it works."""

    deletes: str | None

    async def edit_image(self, job: CoverEditJob) -> bytes:
        assert job.claim is not None
        assert await job.claim()
        if self.deletes is None:
            return cover_png()
        await _delete_carousel(self.deletes)
        return cover_png()


async def _started(
    session: AsyncSession, project_id: str, photo: str
) -> CoverGenerationRun:
    project = (await carousel(project_id)).to_entity()
    return await cover_generation_service(session).start(
        StartCoverGeneration(
            project=project,
            user_id=str(project.owner_id),
            photo_ids=(UUID(photo),),
            prompt=PROMPT,
            confirmed=True,
        )
    )


# Scenario: The carousel is deleted while its cover is generated
# Scenario: A generated cover belongs to the company of its carousel
# (tests/features/saved_covers_ae0688.feature)
@pytest.mark.parametrize("deleted", [True, False])
@pytest.mark.parametrize(
    ("key", "stored"),
    [(TEST_COMPANY, TEST_COMPANY), ("pedro", "pedro"), (None, "pedro")],
)
async def test_a_cover_keeps_the_company_its_generation_started_with(
    client: AsyncClient, owner: str, key: str | None, stored: str, deleted: bool
) -> None:
    photo = str(await hook_photo_id(client))
    project_id = await new_carousel(owner, business_profile_key=key)
    wiring = CoverRunWiring(
        editor=_SlowEditor(project_id if deleted else None),
        render_prompt=str,
        now=utc_now,
    )
    async with get_session_maker()() as session:
        run = await _started(session, project_id, photo)
        status = await cover_generation_runner(session, wiring).run(run)

    assert status is CoverGenerationStatus.SUCCEEDED
    (cover,) = await role_cover_assets()
    assert (await asset_row(cover)).business_profile_key == stored


# Scenario: A cover without a known company is not stored
async def test_a_cover_without_a_known_company_is_refused(
    client: AsyncClient, owner: str
) -> None:
    photo = str(await hook_photo_id(client))
    project_id = await new_carousel(owner)
    async with get_session_maker()() as session:
        run = replace(await _started(session, project_id, photo), company="")
        await _delete_carousel(project_id)
        with pytest.raises(RuntimeError, match="cover_company_unknown"):
            await EditorialCoverResults(session).store(run, cover_png())

    assert await role_cover_assets() == []
    assert [row["status"] for row in await generation_rows()] == ["pending"]


@dataclass
class _StoredGate(actions._Editorial):
    """A final review at the lock version stored on the carousel."""

    async def read_gate(self, project_id: str) -> GateSnapshot:
        version = (await carousel(project_id)).lock_version
        return replace(actions._snapshot(), lock_version=version)


@dataclass
class _SentReviews:
    """Records each new review on the run, as the notifier does."""

    runs: actions._Runs
    sent: list[OwnerReadyNotice] = field(default_factory=list)

    async def notify_ready(self, notice: OwnerReadyNotice) -> None:
        self.sent.append(notice)
        log = self.runs.run.notice_log
        project_id = str(self.runs.run.carousel_project_id)
        review = ReviewRecord(
            revision=(await carousel(project_id)).lock_version,
            album_ids=(2,),
            keyboard_id=_NEW_MESSAGE,
        )
        self.runs.run = replace(
            self.runs.run, notice_log=NoticeLog(reviews=(*log.reviews, review))
        )


def _world_of(project_id: str, session: AsyncSession) -> actions._World:
    """A review of the stored carousel, with its saved covers on offer."""
    world = actions._world()
    world.runs.run = replace(world.runs.run, carousel_project_id=project_id)
    world.editorial = _StoredGate()
    world.service = OwnerActionService(
        replace(
            world.service._deps,
            editorial=world.editorial,
            saved_covers=EditorialSavedCovers(session),
        )
    )
    return world


async def _approve(world: actions._World, update_id: int, message_id: int) -> None:
    tap = actions._tap(update_id, actions._action("pubnow", world))
    await actions._handle(world, replace(tap, message_id=message_id))


# Scenario: The old review cannot approve a cover changed on Telegram
async def test_after_a_tap_only_the_new_review_can_approve(
    owner: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    renders = install_renders(monkeypatch)
    cover = await save_cover(CoverSeed(owner_id=owner, color=1))
    project_id = await new_carousel(
        owner, status="completed", phase_status="awaiting_human", lock_version=4
    )
    async with get_session_maker()() as session:
        world = _world_of(project_id, session)
        reviews = _SentReviews(world.runs)
        (offered,) = (await EditorialSavedCovers(session).menu(project_id)).covers
        run_id = world.runs.run.run_id
        await actions._handle(
            world, actions._tap(1, f"ap:sp:{run_id}:{cover_token(offered)}")
        )
        await AutopilotRunner(
            RunnerDependencies(
                runs=world.runs,
                topics=actions._Topics(),
                editorial=world.editorial,
                notices=reviews,
                recovery=_Recovery(runs=world.runs),
                owner_user_id=owner,
                inputs=FakeProjectInputs(),
                covers=_Offers(),
                saved_covers=EditorialSavedCovers(session),
                cover_switch=EditorialCoverSwitcher(session),
            )
        ).tick()

        shown = (await carousel(project_id)).slide_cover
        assert shown is not None
        assert (shown["asset_id"], renders) == (cover, [project_id])
        assert len(reviews.sent) == 1

        await _approve(world, 2, _OLD_MESSAGE)
        assert world.messenger.answers[-1].text == ANSWER_REVIEW_REPLACED
        assert (world.editorial.resumes, world.release.ids) == ([], [])
        assert world.runs.run.state is AutopilotRunState.AWAITING_OWNER

        await _approve(world, 3, _NEW_MESSAGE)
        assert [call.expected_version for call in world.editorial.resumes] == [5]
        assert world.runs.run.state is AutopilotRunState.PUBLISHING
