"""Slide 1 of a run that finds its cover: which one it is, and what may replace it.

It stands in front of the GrokBot offers: for a run about news (or one that asked for
it) slide 1 is the cover the owner chose, else the source's screenshot, else a photo of
a free library, else a designed cover. It never falls back to the default slide 1, which
may show a person. Any other run gets exactly what the GrokBot offers say.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Protocol

from rag_backend.domain.models.slide_cover import SlideCover
from rag_backend.modules.autopilot.domain.cover_offer import CoverOffer
from rag_backend.modules.autopilot.domain.cover_ports import CoverOffers
from rag_backend.modules.autopilot.domain.found_cover import CoverSubject, PhotoFound
from rag_backend.modules.autopilot.domain.found_cover_offer import FoundCoverOffer
from rag_backend.modules.autopilot.domain.found_cover_state import (
    CoverChoice,
    CoverStudio,
    FoundCover,
    FoundCoverStore,
)
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
    TopicCandidate,
)
from rag_backend.modules.autopilot.domain.ports import TopicCandidateRepository


class BotCovers(CoverOffers, Protocol):
    """The GrokBot offers, with the cover also while nobody chose it."""

    async def offered_cover(self, run: AutopilotRun) -> SlideCover | None:
        """The run's cover, chosen or not."""
        ...


class Finder(Protocol):
    """Whoever finds the photos for a subject."""

    async def find(self, subject: CoverSubject) -> tuple[PhotoFound, ...]:
        """The photos that may be the cover, best first."""
        ...


class SlideOne(Protocol):
    """Reads what slide 1 of a carousel shows."""

    async def cover_of(self, project_id: str) -> SlideCover | None:
        """The cover on slide 1; None for the default one."""
        ...


@dataclass(frozen=True, kw_only=True)
class FoundCoverDeps:
    """What the choice needs. ``owner_id`` is who the autopilot works for.

    Not ``enabled`` where the template draws its own cover and shows no picture.
    """

    bot: BotCovers
    topics: TopicCandidateRepository
    store: FoundCoverStore
    finder: Finder
    studio: CoverStudio
    slide: SlideOne
    owner_id: str
    for_company: bool = False
    enabled: bool = True


class FoundCovers:
    """``CoverOffers`` for every run, with found covers for those that get one."""

    def __init__(self, deps: FoundCoverDeps) -> None:
        self._deps = deps

    async def offer(self, run: AutopilotRun) -> CoverOffer | None:
        """The GrokBot cover to offer beside what slide 1 shows.

        Before the carousel exists a screenshot needs no question: it is used anyway.
        """
        offer = await self._deps.bot.offer(run)
        if offer is None or await self._topic(run) is None:
            return offer
        waits = run.state is AutopilotRunState.AWAITING_THESIS
        if waits and offer.is_screenshot:
            return None
        if waits:
            return replace(offer, pov=False)
        on_slide = await self._on_slide(run)
        cover = await self._deps.bot.offered_cover(run)
        same = on_slide and cover and on_slide.asset_id == cover.asset_id
        return None if same else replace(offer, chosen=False)

    async def chosen_cover(self, run: AutopilotRun) -> SlideCover | None:
        """The cover for slide 1; None only for a run that finds none."""
        chosen = await self._deps.bot.chosen_cover(run)
        topic = await self._topic(run)
        if topic is None:
            return chosen
        kept = await self._deps.bot.offered_cover(run) if chosen is not None else None
        if kept is not None:
            return kept
        found = await self._deps.store.get(topic.candidate_id)
        cover = await self._wanted(run, topic, found)
        return cover or await self._designed(topic)

    async def found_offer(self, run: AutopilotRun) -> FoundCoverOffer | None:
        """What the review says about slide 1; None for a run with the default one."""
        topic = await self._topic(run)
        on_slide = await self._on_slide(run) if topic is not None else None
        if topic is None or on_slide is None:
            return None
        found = await self._deps.store.get(topic.candidate_id)
        own = await self._deps.studio.own_photo(self._deps.owner_id)
        shows_own = found.choice is CoverChoice.OWN
        return FoundCoverOffer(
            kind=on_slide.kind,
            photo=on_slide.photo,
            source=on_slide.credit,
            other_photo=found.offers_photo(on_slide),
            own_photo=own is not None and not shows_own,
            for_company=self._deps.for_company,
        )

    async def choose(self, run: AutopilotRun, choice: CoverChoice) -> None:
        """Keep the owner's tap; ``chosen_cover`` carries it out."""
        found = await self._deps.store.get(run.topic_candidate_id)
        chosen = replace(found, choice=choice)
        if choice is CoverChoice.PHOTO:
            chosen = found.with_other_photo(await self._on_slide(run))
        await self._deps.store.save(chosen)

    async def _topic(self, run: AutopilotRun) -> TopicCandidate | None:
        """The topic of a run that finds its cover, else None."""
        if not self._deps.enabled:
            return None
        topic = await self._deps.topics.get_topic(run.topic_candidate_id)
        return topic if topic is not None and topic.finds_cover else None

    async def _on_slide(self, run: AutopilotRun) -> SlideCover | None:
        if run.carousel_project_id is None:
            return None
        return await self._deps.slide.cover_of(run.carousel_project_id)

    async def _wanted(
        self, run: AutopilotRun, topic: TopicCandidate, found: FoundCover
    ) -> SlideCover | None:
        """What was asked for; None when a designed cover must do."""
        if found.choice is CoverChoice.DESIGNED:
            return None
        if found.choice is CoverChoice.OWN:
            return await self._deps.studio.own_photo(self._deps.owner_id)
        if found.choice is None:
            sent = await self._deps.bot.offered_cover(run)
            if sent is not None and sent.is_screenshot:
                return sent
        return await self._photo(topic, found)

    async def _photo(
        self, topic: TopicCandidate, found: FoundCover
    ) -> SlideCover | None:
        """The photo at hand, else the next one its library still gives."""
        if not found.searched:
            lately = await self._deps.store.shown_lately()
            subject = replace(self._subject(topic), shown_lately=lately)
            photos = await self._deps.finder.find(subject)
            found = replace(found, searched=True, photos=photos)
            await self._deps.store.save(found)
        while found.photo is None and found.shown < len(found.photos):
            taken = await self._deps.studio.take(
                found.photos[found.shown], self._deps.owner_id
            )
            shown = found.shown if taken is not None else found.shown + 1
            found = replace(found, photo=taken, shown=shown)
            await self._deps.store.save(found)
        return found.photo

    async def _designed(self, topic: TopicCandidate) -> SlideCover:
        found = await self._deps.store.get(topic.candidate_id)
        if found.designed is not None:
            return found.designed
        drawn = await self._deps.studio.draw(self._subject(topic))
        await self._deps.store.save(replace(found, designed=drawn))
        return drawn

    def _subject(self, topic: TopicCandidate) -> CoverSubject:
        return CoverSubject(
            topic_id=str(topic.candidate_id),
            owner_id=self._deps.owner_id,
            title=topic.title,
            angle=topic.angle,
            brief=topic.brief,
            keywords=topic.cover_keywords,
        )


__all__ = [
    "BotCovers",
    "Finder",
    "FoundCoverDeps",
    "FoundCovers",
    "SlideOne",
]
