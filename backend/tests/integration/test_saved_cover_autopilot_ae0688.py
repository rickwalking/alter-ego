"""The saved covers of the autopilot: Telegram's choice and the monthly limit.

Gherkin: tests/features/saved_covers_ae0688.feature. The library, the picture files
and the switch are real; the render is stubbed.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from rag_backend.domain.constants.carousel_autofix import AUTOFIX_STATUS_CONFLICT
from rag_backend.domain.models import CarouselProject, UserRole
from rag_backend.domain.models.carousel_creator_asset import CarouselCreatorAsset
from rag_backend.domain.models.saved_cover import CoverShelf, saved_slide_cover
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.config import get_session_maker
from rag_backend.modules.autopilot.domain.cover_limit import CoverLimitRefusal
from rag_backend.modules.autopilot.domain.cover_ports import (
    CoverSwitchCommand,
    CoverSwitchStatus,
)
from rag_backend.modules.autopilot.infrastructure import cover_autostart
from rag_backend.modules.autopilot.infrastructure.cover_autostart import (
    EditorialAutoCoverScheduler,
)
from rag_backend.modules.autopilot.infrastructure.cover_images import (
    EditorialCoverSwitcher,
)
from rag_backend.modules.autopilot.infrastructure.saved_covers import (
    EditorialSavedCovers,
)
from rag_backend.modules.editorial.infrastructure import saved_cover_fallback
from rag_backend.modules.editorial.public import (
    AutoCoverOutcome,
    MonthlyCoverLimit,
    SavedCovers,
    use_least_used_cover,
)
from tests.integration.conftest import create_test_user
from tests.integration.cover_generation_support import install_renders, set_project
from tests.integration.saved_cover_support import (
    CoverSeed,
    asset_row,
    carousel,
    generations,
    new_carousel,
    put_on_slide_one,
    save_cover,
)
from tests.support.served_companies import TEST_COMPANY

pytestmark = pytest.mark.integration


@pytest.fixture
async def owner(client: AsyncClient, asset_dirs: Path) -> str:
    del client, asset_dirs
    return str((await create_test_user("owner@integration.test", UserRole.ADMIN)).id)


@pytest.fixture
def company(monkeypatch: pytest.MonkeyPatch, asset_dirs: Path) -> Iterator[str]:
    del asset_dirs
    monkeypatch.setenv("BUSINESS_PROFILE_TENANTS", TEST_COMPANY)
    get_settings.cache_clear()
    yield TEST_COMPANY
    get_settings.cache_clear()


async def _cover_of(project_id: str) -> str | None:
    cover = (await carousel(project_id)).slide_cover
    return None if cover is None else str(cover["asset_id"])


async def _menu(project_id: str) -> tuple[list[str], bool]:
    async with get_session_maker()() as session:
        menu = await EditorialSavedCovers(session).menu(project_id)
    assert all(Path(cover.path).is_file() for cover in menu.covers)
    return [str(cover.asset_id) for cover in menu.covers], menu.photo_back


async def _slide_cover(project_id: str, asset_id: str) -> str | None:
    async with get_session_maker()() as session:
        found = await EditorialSavedCovers(session).slide_cover(
            project_id, UUID(asset_id)
        )
    return None if found is None else str(found.asset_id)


async def _hide(owner: str, asset_id: str) -> None:
    async with get_session_maker()() as session:
        shelf = CoverShelf(company="pedro", owner_id=owner)
        assert await SavedCovers(session).hide(shelf, UUID(asset_id))


# Scenario: A few covers at a time
# Scenario: Go back to the library photo
async def test_the_menu_leaves_out_the_cover_on_slide_one(owner: str) -> None:
    current = await save_cover(CoverSeed(owner_id=owner, color=1))
    often = await save_cover(CoverSeed(owner_id=owner, color=2))
    fresh = await save_cover(CoverSeed(owner_id=owner, color=3))
    hidden = await save_cover(CoverSeed(owner_id=owner, color=4))
    await _hide(owner, hidden)
    await put_on_slide_one(often)
    project_id = await put_on_slide_one(current, hook_asset_id=fresh)

    assert await _menu(project_id) == ([fresh, often], True)


# Scenario: The review offers the saved covers only when there are some
async def test_nothing_to_offer(owner: str) -> None:
    assert await _menu(await new_carousel(owner)) == ([], False)
    await save_cover(CoverSeed(owner_id=owner, color=1))
    news = await new_carousel(owner, content_mode="news_analysis")
    assert await _menu(news) == ([], False)
    assert await _menu(str(uuid4())) == ([], False)


# Scenario: A forged Telegram choice changes nothing
async def test_the_worker_refuses_a_cover_the_carousel_may_not_use(
    owner: str, company: str
) -> None:
    mine = await save_cover(CoverSeed(owner_id=owner, color=1))
    hidden = await save_cover(CoverSeed(owner_id=owner, color=2))
    theirs = await save_cover(CoverSeed(owner_id=owner, color=3, company=company))
    await _hide(owner, hidden)
    personal = await new_carousel(owner)
    business = await new_carousel(owner, business_profile_key=company)

    assert await _slide_cover(personal, mine) == mine
    assert await _slide_cover(business, theirs) == theirs
    for project_id, asset_id in (
        (personal, theirs),
        (personal, hidden),
        (personal, str(uuid4())),
        (business, mine),
        (str(uuid4()), mine),
    ):
        assert await _slide_cover(project_id, asset_id) is None
    assert await _menu(business) == ([theirs], False)
    assert await _menu(personal) == ([mine], False)


# Scenario: Another company
async def test_a_forged_switch_never_reaches_slide_one(
    owner: str, company: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    renders = install_renders(monkeypatch)
    theirs = await save_cover(CoverSeed(owner_id=owner, color=1, company=company))
    project_id = await new_carousel(owner, status="completed", lock_version=4)
    row = await asset_row(theirs)
    async with get_session_maker()() as session:
        status = await EditorialCoverSwitcher(session).switch(
            CoverSwitchCommand(
                project_id=project_id,
                expected_version=4,
                cover=saved_slide_cover(row.to_entity()),
            )
        )

    assert status is CoverSwitchStatus.MISSING
    assert (await _cover_of(project_id), renders) == (None, [])


# Scenario: Reuse a cover on Telegram
async def test_the_switch_gives_the_review_a_new_version(
    owner: str, asset_dirs: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    renders = install_renders(monkeypatch)
    cover = await save_cover(CoverSeed(owner_id=owner, color=1))
    project_id = await new_carousel(owner, status="completed", lock_version=4)
    async with get_session_maker()() as session:
        chosen = await EditorialSavedCovers(session).slide_cover(
            project_id, UUID(cover)
        )
        status = await EditorialCoverSwitcher(session).switch(
            CoverSwitchCommand(project_id=project_id, expected_version=4, cover=chosen)
        )

    assert status is CoverSwitchStatus.SWITCHED
    row = await carousel(project_id)
    assert (await _cover_of(project_id), row.lock_version) == (cover, 5)
    assert renders == [project_id]
    staged = (await asset_row(cover)).relative_path
    assert (asset_dirs / "output" / project_id / str(staged)).is_file()


class _Notice:
    def __init__(self) -> None:
        self.refusals: list[CoverLimitRefusal] = []

    async def refused(self, refusal: CoverLimitRefusal) -> None:
        self.refusals.append(refusal)


async def _start(
    monkeypatch: pytest.MonkeyPatch, project_id: str, outcome: AutoCoverOutcome
) -> _Notice:
    """An automatic start whose new cover was answered with ``outcome``."""

    async def _refused(_session: object, _project_id: str) -> AutoCoverOutcome:
        return outcome

    monkeypatch.setattr(cover_autostart, "schedule_autopilot_cover", _refused)
    notice = _Notice()
    await EditorialAutoCoverScheduler(
        lambda: get_session_maker()(), consent=True, limit_notice=notice
    ).start_cover(project_id)
    return notice


def _limit(owner: str) -> AutoCoverOutcome:
    return AutoCoverOutcome(
        scheduled=False,
        monthly_limit=MonthlyCoverLimit(
            owner_id=owner, limit=100, counts_attempts=False
        ),
    )


# Scenario: The monthly limit is reached
async def test_the_least_used_cover_takes_the_place_of_a_new_one(
    owner: str, company: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    often = await save_cover(CoverSeed(owner_id=owner, color=3))
    least = await save_cover(CoverSeed(owner_id=owner, color=2))
    hidden = await save_cover(CoverSeed(owner_id=owner, color=4))
    await save_cover(CoverSeed(owner_id=owner, color=5, company=company))
    await _hide(owner, hidden)
    await put_on_slide_one(often)
    project_id = await new_carousel(owner)
    before = await generations()

    notice = await _start(monkeypatch, project_id, _limit(owner))

    assert await _cover_of(project_id) == least
    assert await generations() == before
    assert len(notice.refusals) == 1


# Scenario: The monthly limit is reached and there is no saved cover
async def test_the_photo_stays_without_a_saved_cover(
    owner: str, company: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    await save_cover(CoverSeed(owner_id=owner, color=1, company=company))
    project_id = await new_carousel(owner)

    await _start(monkeypatch, project_id, _limit(owner))

    assert await _cover_of(project_id) is None
    assert (await carousel(project_id)).lock_version == 1


# Scenario: Another refusal does not use a saved cover
async def test_another_refusal_keeps_the_photo(
    owner: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    await save_cover(CoverSeed(owner_id=owner, color=1))
    project_id = await new_carousel(owner)

    notice = await _start(
        monkeypatch,
        project_id,
        AutoCoverOutcome(scheduled=False, reason="bridge_unavailable"),
    )

    assert (await _cover_of(project_id), notice.refusals) == (None, [])


# Scenario: The autopilot never replaces a cover the owner chose
async def test_a_chosen_cover_is_never_replaced(
    owner: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    await save_cover(CoverSeed(owner_id=owner, color=1))
    chosen = await save_cover(CoverSeed(owner_id=owner, color=2))
    project_id = await put_on_slide_one(chosen)

    await _start(monkeypatch, project_id, _limit(owner))

    assert await _cover_of(project_id) == chosen


# Scenario: The autopilot never replaces a cover the owner chose
async def test_a_choice_made_meanwhile_wins(
    owner: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    offered = await save_cover(CoverSeed(owner_id=owner, color=1))
    chosen = await save_cover(CoverSeed(owner_id=owner, color=2))
    project_id = await new_carousel(owner)
    row = await asset_row(chosen)
    covers = SavedCovers.for_carousel

    async def _owner_is_faster(
        self: SavedCovers, project: CarouselProject
    ) -> tuple[CarouselCreatorAsset, ...]:
        found = await covers(self, project)
        await set_project(
            project_id, slide_cover=saved_slide_cover(row.to_entity()).to_row()
        )
        return found

    monkeypatch.setattr(SavedCovers, "for_carousel", _owner_is_faster)

    assert await use_least_used_cover(get_session_maker(), project_id) is None
    assert offered != chosen
    assert await _cover_of(project_id) == chosen


# Scenario: The monthly limit is reached
@pytest.mark.parametrize(
    "values",
    [
        {"status": "completed"},
        {"status": "failed"},
        {"phase_status": "in_progress"},
    ],
)
async def test_a_carousel_past_its_start_is_left_alone(
    owner: str, values: dict[str, str]
) -> None:
    await save_cover(CoverSeed(owner_id=owner, color=1))
    project_id = await new_carousel(owner, **values)

    assert await use_least_used_cover(get_session_maker(), project_id) is None
    assert await use_least_used_cover(get_session_maker(), str(uuid4())) is None
    assert await _cover_of(project_id) is None


# Scenario: The monthly limit is reached and there is no saved cover
async def test_conflicts_give_up_after_a_few_tries(
    owner: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    await save_cover(CoverSeed(owner_id=owner, color=1))
    project_id = await new_carousel(owner)
    tries: list[object] = []

    async def _conflict(_session: object, choice: object) -> str:
        tries.append(choice)
        return AUTOFIX_STATUS_CONFLICT

    monkeypatch.setattr(saved_cover_fallback, "store_cover_if_unchanged", _conflict)

    assert await use_least_used_cover(get_session_maker(), project_id) is None
    assert len(tries) == 3


# Scenario: The monthly limit is reached and there is no saved cover
async def test_a_crash_keeps_the_photo_and_the_notice(
    owner: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def _down(_sessions: object, _project_id: str) -> None:
        raise RuntimeError("down")

    monkeypatch.setattr(cover_autostart, "use_least_used_cover", _down)
    project_id = await new_carousel(owner)

    notice = await _start(monkeypatch, project_id, _limit(owner))

    assert (await _cover_of(project_id), len(notice.refusals)) == (None, 1)
