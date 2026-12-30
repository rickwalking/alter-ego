"""Slide 1 of a news run: the order of covers, the owner's choice, the runner.

Gherkin: tests/features/found_covers_ae0813.feature
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import pytest

from rag_backend.modules.autopilot.application.found_covers import (
    FoundCoverDeps,
    FoundCovers,
)
from rag_backend.modules.autopilot.application.runner import (
    AutopilotRunner,
    RunnerDependencies,
)
from rag_backend.modules.autopilot.domain.found_cover_state import CoverChoice
from rag_backend.modules.autopilot.domain.gate import ProjectSpec
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
    TopicCandidate,
)
from tests.support.found_covers import (
    CHIP,
    OWNER,
    Bot,
    Finding,
    Memory,
    Slide,
    Studio,
    Topics,
    cover,
    photo_name,
    run_of,
    topic,
)
from tests.unit.modules.autopilot.project_inputs_fake import FakeProjectInputs
from tests.unit.modules.autopilot.test_autopilot_runner import (
    _OWNER,
    _Editorial,
    _Notices,
    _Recovery,
    _Runs,
)

pytestmark = pytest.mark.unit
FIRST, SECOND = photo_name("a"), photo_name("b")


@dataclass
class World:
    """A run of one topic with everything its cover needs."""

    topic: TopicCandidate = field(default_factory=topic)
    bot: Bot = field(default_factory=Bot)
    finder: Finding = field(default_factory=lambda: Finding((FIRST, SECOND)))
    studio: Studio = field(default_factory=Studio)
    slide: Slide = field(default_factory=Slide)
    memory: Memory = field(default_factory=Memory)
    for_company: bool = False
    enabled: bool = True

    @property
    def covers(self) -> FoundCovers:
        return FoundCovers(
            FoundCoverDeps(
                bot=self.bot,
                topics=Topics(self.topic),
                store=self.memory,
                finder=self.finder,
                studio=self.studio,
                slide=self.slide,
                owner_id=OWNER,
                for_company=self.for_company,
                enabled=self.enabled,
            )
        )

    def run(
        self, state: AutopilotRunState = AutopilotRunState.QUEUED, **changes: object
    ) -> AutopilotRun:
        return replace(run_of(self.topic, state), **changes)

    async def review(self) -> AutopilotRun:
        """The run in review, its cover on slide 1."""
        run = self.run(AutopilotRunState.AWAITING_OWNER, carousel_project_id="p-1")
        self.slide.shows = await self.covers.chosen_cover(run)
        return run

    async def tap(self, run: AutopilotRun, choice: CoverChoice) -> None:
        """The owner's choice, carried out on slide 1."""
        await self.covers.choose(run, choice)
        self.slide.shows = await self.covers.chosen_cover(run)


# Scenario: The screenshot of the source comes first
@pytest.mark.asyncio
async def test_the_screenshot_comes_first() -> None:
    sent = cover("screenshot")
    world = World(bot=Bot(sent))
    assert await world.covers.chosen_cover(world.run()) == sent
    assert world.finder.subjects == []


# Scenario: A generated picture of the bot is not used by itself
@pytest.mark.asyncio
async def test_a_generated_picture_waits_for_the_owner() -> None:
    sent = cover("ai_image")
    world = World(bot=Bot(sent))
    shown = await world.covers.chosen_cover(world.run())
    assert shown == world.studio.taken["a"]
    chosen = await world.covers.chosen_cover(world.run(cover_chosen=True))
    assert chosen == sent


# Scenario: A photo of a free library comes next
@pytest.mark.asyncio
async def test_a_photo_with_its_credit() -> None:
    world = World(topic=topic(cover_keywords=(CHIP,)))
    world.memory.lately = frozenset({SECOND})
    shown = await world.covers.chosen_cover(world.run())
    assert shown is not None
    assert shown.kind == "photo"
    assert shown.photo is not None
    asked = world.finder.subjects[0]
    assert (asked.title, asked.keywords) == (world.topic.title, (CHIP,))
    assert asked.shown_lately == {SECOND}


# Scenario: A designed cover when no photo fits
@pytest.mark.asyncio
async def test_a_designed_cover_when_no_photo_fits() -> None:
    world = World(finder=Finding())
    first = await world.covers.chosen_cover(world.run())
    assert first is not None
    assert (first.kind, first.photo) == ("designed", None)
    assert await world.covers.chosen_cover(world.run()) == first
    assert len(world.studio.drawn) == 1


# Scenario: The search is done once for a run
@pytest.mark.asyncio
@pytest.mark.parametrize("photos", [(FIRST,), ()])
async def test_the_search_is_done_once(photos: tuple[object, ...]) -> None:
    world = World(finder=Finding(photos))
    for _ in range(3):
        await world.covers.chosen_cover(world.run())
    assert len(world.finder.subjects) == 1


# Scenario: A photo that is no longer free is passed over
@pytest.mark.asyncio
async def test_a_photo_that_is_gone_is_passed_over() -> None:
    world = World(studio=Studio(gone=("a",)))
    shown = await world.covers.chosen_cover(world.run())
    assert shown == world.studio.taken["b"]
    all_gone = World(studio=Studio(gone=("a", "b")))
    drawn = await all_gone.covers.chosen_cover(all_gone.run())
    assert drawn is not None
    assert drawn.kind == "designed"


@pytest.mark.asyncio
@pytest.mark.parametrize("chosen", [True, False])
async def test_an_opinion_without_the_wish_stays_as_it_was(*, chosen: bool) -> None:
    sent = cover("ai_image")
    world = World(topic=topic("pov"), bot=Bot(sent))
    run = world.run(cover_chosen=chosen)
    assert await world.covers.chosen_cover(run) == (sent if chosen else None)
    assert await world.covers.offer(run) == await world.bot.offer(run)
    assert await world.covers.found_offer(run) is None
    assert world.finder.subjects == []


@pytest.mark.asyncio
async def test_a_template_that_draws_its_own_cover_finds_none() -> None:
    world = World(enabled=False)
    assert await world.covers.chosen_cover(world.run()) is None


@pytest.mark.asyncio
async def test_a_chosen_cover_whose_file_is_gone_is_replaced() -> None:
    world = World(bot=Bot())
    shown = await world.covers.chosen_cover(world.run(cover_chosen=True))
    assert shown == world.studio.taken["a"]


# Scenario: Another photo
@pytest.mark.asyncio
async def test_another_photo_and_then_no_more() -> None:
    world = World()
    run = await world.review()
    offer = await world.covers.found_offer(run)
    assert offer is not None
    assert offer.other_photo
    await world.tap(run, CoverChoice.PHOTO)
    assert world.slide.shows == world.studio.taken["b"]
    after = await world.covers.found_offer(run)
    assert after is not None
    assert not after.other_photo


# Scenario: A designed cover instead
@pytest.mark.asyncio
async def test_a_designed_cover_and_back() -> None:
    world = World()
    run = await world.review()
    photo = world.slide.shows
    await world.tap(run, CoverChoice.DESIGNED)
    assert world.slide.shows == world.studio.drawn[0]
    await world.tap(run, CoverChoice.PHOTO)
    assert world.slide.shows == photo


@pytest.mark.asyncio
async def test_a_photo_instead_of_the_screenshot() -> None:
    world = World(bot=Bot(cover("screenshot")))
    run = await world.review()
    assert await world.covers.offer(run) is None
    await world.tap(run, CoverChoice.PHOTO)
    assert world.slide.shows == world.studio.taken["a"]
    offer = await world.covers.offer(run)
    assert offer is not None
    assert not offer.chosen


# Scenario: The person's own photo instead
@pytest.mark.asyncio
async def test_the_own_photo_instead() -> None:
    own = cover("ai_image")
    world = World(topic=topic("pov_news"), studio=Studio(own=own))
    run = await world.review()
    offer = await world.covers.found_offer(run)
    assert offer is not None
    assert offer.own_photo
    await world.tap(run, CoverChoice.OWN)
    assert world.slide.shows == own
    after = await world.covers.found_offer(run)
    assert after is not None
    assert not after.own_photo


@pytest.mark.asyncio
async def test_nobody_is_asked_about_the_screenshot_before_the_carousel() -> None:
    waiting = AutopilotRunState.AWAITING_THESIS
    shot = World(topic=topic("pov_news"), bot=Bot(cover("screenshot")))
    assert await shot.covers.offer(shot.run(waiting)) is None
    made = World(topic=topic("pov_news"), bot=Bot(cover("ai_image")))
    offer = await made.covers.offer(made.run(waiting))
    assert offer is not None
    assert not offer.pov


@pytest.mark.asyncio
async def test_a_carousel_that_shows_its_default_has_no_offer() -> None:
    world = World()
    run = world.run(AutopilotRunState.AWAITING_OWNER, carousel_project_id="p-1")
    assert await world.covers.found_offer(run) is None


@dataclass
class _Specs(_Editorial):
    specs: list[ProjectSpec] = field(default_factory=list)

    async def create_project(self, spec: ProjectSpec) -> str:
        self.specs.append(spec)
        return await super().create_project(spec)


@dataclass
class _AutoCover:
    started: list[str] = field(default_factory=list)

    async def start_cover(self, project_id: str) -> None:
        self.started.append(project_id)


async def _start(world: World, hook: str | None) -> tuple[_Runs, _Specs, _AutoCover]:
    run = replace(world.run(), pov_thesis="A tese.")
    runs, editorial, auto = _Runs(run=run, topic=world.topic), _Specs(), _AutoCover()
    runner = AutopilotRunner(
        RunnerDependencies(
            runs=runs,
            topics=runs,
            editorial=editorial,
            notices=_Notices(),
            recovery=_Recovery(runs=runs),
            owner_user_id=_OWNER,
            inputs=FakeProjectInputs(hook=hook),
            covers=world.covers,
            auto_cover=auto,
        )
    )
    await runner.tick()
    return runs, editorial, auto


# Scenario: A found cover starts no cover generation
@pytest.mark.asyncio
async def test_no_cover_is_generated_for_news() -> None:
    _runs, editorial, auto = await _start(World(), "h-1")
    assert editorial.specs[0].cover is not None
    assert auto.started == []


@pytest.mark.asyncio
async def test_an_opinion_still_gets_its_generated_cover() -> None:
    _runs, editorial, auto = await _start(World(topic=topic("pov")), "h-1")
    assert editorial.specs[0].cover is None
    assert len(auto.started) == 1


# Scenario: A news opinion starts without a photo of the person
@pytest.mark.asyncio
async def test_a_news_opinion_starts_without_a_photo_of_the_person() -> None:
    runs, editorial, _auto = await _start(World(topic=topic("pov_news")), None)
    assert editorial.specs[0].cover is not None
    assert runs.run.state is AutopilotRunState.GENERATING
