"""Accept a scout topic batch: store candidates and queue within the daily cap.

The unit of work commits once, after every insert for the batch. A second
post of the same signal hash does not create another run.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from uuid import UUID, uuid4

import structlog

from rag_backend.modules.autopilot.application.intake_backlog import (
    IntakeBacklog,
    merge_rejections,
)
from rag_backend.modules.autopilot.constants import (
    LOG_TOPIC_INTAKE,
    REASON_DUPLICATE_TOPIC,
    STATUS_CANDIDATE_ACCEPTED,
)
from rag_backend.modules.autopilot.cover_constants import (
    FIELD_COVER_ASSET_ID,
    REASON_COVER_ASSET_UNKNOWN,
    REASON_COVER_ASSET_USED,
)
from rag_backend.modules.autopilot.domain.backlog import BacklogStore, NoBacklog
from rag_backend.modules.autopilot.domain.cover import CoverAsset, CoverFacts
from rag_backend.modules.autopilot.domain.cover_ports import (
    CoverClaim,
    CoverIntakeStore,
)
from rag_backend.modules.autopilot.domain.intake import (
    IntakeFacts,
    IntakePlan,
    NewCandidate,
    PreparedProposal,
    ProposalInput,
    TopicRejection,
    plan_intake,
    prepare,
)
from rag_backend.modules.autopilot.domain.models import TopicCandidate
from rag_backend.modules.autopilot.domain.ports import (
    Clock,
    DayWindow,
    HashLookup,
    QueuedRunCommand,
    TopicIntakeStore,
)
from rag_backend.modules.autopilot.domain.pov_schedule import sao_paulo_week
from rag_backend.modules.autopilot.domain.quotes import quote_urls
from rag_backend.modules.autopilot.domain.scout_ports import (
    XPostLookup,
    XPostTextReader,
)
from rag_backend.modules.autopilot.domain.topic_text import (
    carousel_topic_cutoff,
    sao_paulo_day,
    served_url_cutoff,
)

logger = structlog.get_logger()


class _NoCovers:
    """No cover store wired: every named cover is ``cover_asset_unknown``."""

    @staticmethod
    async def covers_by_ids(ids: tuple[UUID, ...]) -> dict[UUID, CoverAsset]:
        """Nothing is known."""
        del ids
        return {}

    @staticmethod
    async def claim_cover(claim: CoverClaim) -> bool:
        """Nothing to claim."""
        del claim
        return False


class _NoStoredPosts:
    """No x-signals reader wired: every quote fails ``quote_source_invalid``."""

    @staticmethod
    async def x_post_texts(query: XPostLookup) -> dict[str, str]:
        """Nothing is known."""
        del query
        return {}


@dataclass(frozen=True, kw_only=True)
class TopicIntakeDependencies:
    """Collaborators for one intake call. One object keeps the constructor small.

    ``posts`` reads the stored x-signals post texts that ``pov_news`` quotes cite;
    ``covers`` resolves the GrokBot covers the topics name (``cover.asset_id``);
    ``backlog`` keeps the themes the daily cap left out for the next morning.
    """

    store: TopicIntakeStore
    clock: Clock
    daily_cap: int
    posts: XPostTextReader = field(default_factory=_NoStoredPosts)
    covers: CoverIntakeStore = field(default_factory=_NoCovers)
    backlog: BacklogStore = field(default_factory=NoBacklog)


@dataclass(frozen=True, kw_only=True)
class TopicIntakeCommand:
    """The schema-valid proposals from one POST."""

    proposals: tuple[ProposalInput, ...]


@dataclass(frozen=True, kw_only=True)
class TopicIntakeResult:
    """Ids stored, runs created, and proposals the response rejects."""

    accepted: tuple[UUID, ...]
    queued: tuple[UUID, ...]
    rejected: tuple[TopicRejection, ...]


class TopicIntakeService:
    """Plan a batch against the database and persist the decision."""

    def __init__(self, deps: TopicIntakeDependencies) -> None:
        self._deps = deps

    async def accept(self, command: TopicIntakeCommand) -> TopicIntakeResult:
        """Store every accepted proposal and queue only those the cap allows."""
        prepared = tuple(prepare(item) for item in command.proposals)
        await self._deps.store.lock_intake()
        facts = await self._facts(prepared)
        backlog = IntakeBacklog(self._deps.backlog, self._deps.store)
        promotion = await backlog.promote(facts, self._deps.clock.now())
        promoted = len(promotion.run_ids)
        facts = replace(facts, runs_today=facts.runs_today + promoted)
        plan = await self._stored(plan_intake(prepared, facts))
        queued = await self._queue(plan)
        full = await backlog.keep_overflow(plan, promotion)
        await self._deps.store.commit()
        result = TopicIntakeResult(
            accepted=plan.accepted_ids,
            queued=(*promotion.run_ids, *queued),
            rejected=merge_rejections(plan.rejected, full),
        )
        _log(result)
        return result

    async def _facts(self, prepared: tuple[PreparedProposal, ...]) -> IntakeFacts:
        now = self._deps.clock.now()
        start, end = sao_paulo_day(now)
        store = self._deps.store
        hashes = tuple(item.signal_hash for item in prepared)
        allowlist = await store.urls_served_since(served_url_cutoff(now))
        known_hashes = await store.ids_for_hashes(HashLookup(hashes=hashes))
        topics = await store.carousel_topics_since(carousel_topic_cutoff(now))
        runs_today = await store.runs_created_between(DayWindow(start=start, end=end))
        return IntakeFacts(
            allowlist=allowlist,
            known_hashes=known_hashes,
            carousel_topics=topics,
            runs_today=runs_today,
            daily_cap=self._deps.daily_cap,
            news_runs_this_week=await self._news_runs_this_week(now),
            post_texts=await self._post_texts(prepared),
            covers=await self._covers(prepared, now),
        )

    async def _covers(
        self, prepared: tuple[PreparedProposal, ...], now: datetime
    ) -> CoverFacts:
        """The stored covers the batch names (no read without)."""
        ids = tuple(
            dict.fromkeys(i.cover_uuid for i in prepared if i.cover_uuid is not None)
        )
        if not ids:
            return CoverFacts(now=now)
        return CoverFacts(assets=await self._deps.covers.covers_by_ids(ids), now=now)

    async def _news_runs_this_week(self, now: datetime) -> int:
        week_start, week_end = sao_paulo_week(now)
        return await self._deps.store.news_runs_created_between(
            DayWindow(start=week_start, end=week_end)
        )

    async def _post_texts(
        self, prepared: tuple[PreparedProposal, ...]
    ) -> dict[str, str]:
        """The stored posts the batch's quotes cite (no read without)."""
        urls = tuple(
            dict.fromkeys(url for item in prepared for url in quote_urls(item.quotes))
        )
        if not urls:
            return {}
        return await self._deps.posts.x_post_texts(XPostLookup(urls=urls))

    async def _stored(self, plan: IntakePlan) -> IntakePlan:
        """Insert new candidates. A hash a concurrent batch won is a duplicate.

        A cover another batch claimed (or the sweep deleted) after the
        facts were read rejects that topic, and its row is removed again.

        A lost row is reported as a duplicate (or a lost cover), not also as capped.
        """
        kept: list[NewCandidate] = []
        lost: list[tuple[NewCandidate, TopicRejection]] = []
        for item in plan.new_candidates:
            rejection = await self._store_one(item)
            if rejection is None:
                kept.append(item)
                continue
            lost.append((item, rejection))
        if not lost:
            return plan
        lost_ids = {item.candidate_id for item, _ in lost}
        lost_titles = {item.proposal.title for item, _ in lost}
        capped = tuple(r for r in plan.rejected if r.title not in lost_titles)
        return IntakePlan(
            accepted_ids=tuple(i for i in plan.accepted_ids if i not in lost_ids),
            new_candidates=tuple(kept),
            rejected=(*capped, *(rejection for _, rejection in lost)),
        )

    async def _store_one(self, item: NewCandidate) -> TopicRejection | None:
        """Insert one candidate and claim its cover; the rejection when lost."""
        if not await self._deps.store.add_candidate(_candidate(item)):
            return _duplicate(item)
        reason = await self._claim_cover(item)
        if reason is None:
            return None
        await self._deps.store.remove_candidate(item.candidate_id)
        return TopicRejection(
            title=item.proposal.title,
            reason=reason,
            index=item.proposal.index,
            field=FIELD_COVER_ASSET_ID,
        )

    async def _claim_cover(self, item: NewCandidate) -> str | None:
        """The stored topic is the cover's one use; None when it is."""
        asset_id = item.proposal.cover_uuid
        if asset_id is None:
            return None
        covers = self._deps.covers
        claim = CoverClaim(asset_id=asset_id, topic_candidate_id=item.candidate_id)
        if await covers.claim_cover(claim):
            return None
        if asset_id in await covers.covers_by_ids((asset_id,)):
            return REASON_COVER_ASSET_USED
        return REASON_COVER_ASSET_UNKNOWN

    async def _queue(self, plan: IntakePlan) -> tuple[UUID, ...]:
        created_at = self._deps.clock.now()
        ranked = sorted(plan.new_candidates, key=_score, reverse=True)
        queued: list[UUID] = []
        for item in ranked:
            run_id = await self._queue_one(item, created_at)
            if run_id is not None:
                queued.append(run_id)
        return tuple(queued)

    async def _queue_one(self, item: NewCandidate, created_at: datetime) -> UUID | None:
        if not item.queue:
            return None
        run_id = uuid4()
        await self._deps.store.add_queued_run(
            QueuedRunCommand(
                run_id=run_id,
                topic_candidate_id=item.candidate_id,
                created_at=created_at,
            )
        )
        return run_id


def _candidate(item: NewCandidate) -> TopicCandidate:
    proposal = item.proposal
    return TopicCandidate(
        candidate_id=item.candidate_id,
        title=proposal.title,
        angle=proposal.angle,
        why_viral=proposal.why_viral,
        audience=proposal.audience,
        niche=proposal.niche,
        brief=proposal.brief,
        sources=proposal.sources,
        score=proposal.score,
        signal_hash=proposal.signal_hash,
        status=STATUS_CANDIDATE_ACCEPTED,
        image_style=proposal.image_style,
        image_guidance=proposal.image_guidance,
        content_mode=proposal.content_mode,
        thesis_draft=proposal.thesis_draft,
        pov_format=proposal.pov_choice.pov_format,
        slide_count=proposal.pov_choice.slide_count,
        quotes=proposal.quotes,
        cover_asset_id=proposal.cover_uuid,
        cover_keywords=proposal.cover_keywords,
    )


def _duplicate(item: NewCandidate) -> TopicRejection:
    return TopicRejection(
        title=item.proposal.title,
        reason=REASON_DUPLICATE_TOPIC,
        index=item.proposal.index,
    )


def _score(item: NewCandidate) -> int:
    return item.proposal.score


def _log(result: TopicIntakeResult) -> None:
    logger.info(
        LOG_TOPIC_INTAKE,
        accepted=len(result.accepted),
        queued=len(result.queued),
        rejected=len(result.rejected),
    )
