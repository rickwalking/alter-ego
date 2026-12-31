"""Approve final review and release the carousel for an owner tap.

Shared by publish-now and scheduling. A carousel whose workflow is
already ``approved_for_publish`` (a schedule the owner cancelled) is not
approved a second time.

The approve is bound to the revision of the message the owner tapped: the
editorial resume runs its lock-version compare-and-set at that revision, so a
review or reminder sent for an older render (slide 1 changed since, the new
review maybe not delivered yet) never approves the current one.
``review_gate`` lets the caller refuse before any run state moves.
"""

from __future__ import annotations

from dataclasses import dataclass

from rag_backend.modules.autopilot.constants import GATE_FINAL_REVIEW
from rag_backend.modules.autopilot.domain.gate import (
    EditorialDriver,
    ResumeCommand,
    ResumeStatus,
)
from rag_backend.modules.autopilot.domain.models import AutopilotRun
from rag_backend.modules.autopilot.domain.owner_ports import (
    CarouselReleaser,
    ReleaseCommand,
)
from rag_backend.modules.autopilot.domain.ports import (
    CarouselPublishSnapshot,
    CarouselPublishSource,
)
from rag_backend.modules.editorial.public import (
    PHASE_STATUS_REJECTED,
    REVIEW_ACTION_APPROVE,
    WORKFLOW_STATUS_APPROVED_FOR_PUBLISH,
)


@dataclass(frozen=True, kw_only=True)
class ReviewGate:
    """The revision an approve answers (None: already approved), and the reject."""

    revision: int | None
    rejected: bool = False


@dataclass(frozen=True, kw_only=True)
class FinalReviewApproval:
    """The editorial approve and the public release, for one request.

    Without ``carousels`` the approve is always sent.
    """

    editorial: EditorialDriver
    release_port: CarouselReleaser
    carousels: CarouselPublishSource | None = None

    async def review_gate(self, run: AutopilotRun) -> ReviewGate:
        """The revision an approve must answer now, and whether it was rejected.

        One gate read for both, so the revision the tap is compared with is the
        one the rejected check saw. The rejected check runs for every carousel. An
        already approved carousel needs no approve (revision None): a slide-1
        change drops the approval in the same commit, so its slide 1 is the
        approved one.
        """
        project_id = run.carousel_project_id or ""
        snapshot = await self.editorial.read_gate(project_id)
        rejected = snapshot.phase_status == PHASE_STATUS_REJECTED
        if _is_approved(await self._snapshot(project_id)):
            return ReviewGate(revision=None, rejected=rejected)
        return ReviewGate(revision=snapshot.lock_version, rejected=rejected)

    async def refusal(self, run: AutopilotRun) -> ResumeStatus | None:
        """Why an approval would be refused now, or None; nothing is approved.

        Asked at the first tap, before any time to post is offered. The approval asks
        again, since the carousel may change in between.
        """
        project_id = run.carousel_project_id or ""
        snapshot = await self._snapshot(project_id)
        if snapshot is not None and snapshot.refusal is not None:
            return ResumeStatus.PUBLICATION_REFUSED
        if _is_approved(snapshot):
            return None
        return await self.editorial.final_refusal(project_id)

    async def approve(
        self, run: AutopilotRun, revision: int | None = None
    ) -> ResumeStatus:
        """Approve final review once, at ``revision``. Already approved is applied.

        Without ``revision`` (no tapped message) the current lock version is used.
        """
        return await self.approve_project(run.carousel_project_id or "", revision)

    async def approve_project(
        self, project_id: str, revision: int | None = None
    ) -> ResumeStatus:
        """Approve the final review of a carousel, with or without an autopilot run.

        Every caller publishes or schedules next, so a business profile that may not
        publish is refused here, before anything is approved.
        """
        snapshot = await self._snapshot(project_id)
        if snapshot is not None and snapshot.refusal is not None:
            return ResumeStatus.PUBLICATION_REFUSED
        if _is_approved(snapshot):
            return ResumeStatus.APPLIED
        if revision is None:
            revision = (await self.editorial.read_gate(project_id)).lock_version
        result = await self.editorial.resume(
            ResumeCommand(
                project_id=project_id,
                action=REVIEW_ACTION_APPROVE,
                expected_version=revision,
                feedback="",
                phase=GATE_FINAL_REVIEW,
            )
        )
        return result.status

    async def is_approved(self, project_id: str) -> bool:
        """The carousel is approved already; nothing is approved here."""
        return _is_approved(await self._snapshot(project_id))

    async def release(self, run: AutopilotRun) -> bool:
        """Make the carousel public. False when it is missing."""
        project_id = run.carousel_project_id or ""
        return await self.release_port.release(ReleaseCommand(project_id=project_id))

    async def _snapshot(self, project_id: str) -> CarouselPublishSnapshot | None:
        return None if self.carousels is None else await self.carousels.load(project_id)


def _is_approved(snapshot: CarouselPublishSnapshot | None) -> bool:
    if snapshot is None:
        return False
    return snapshot.workflow_status == WORKFLOW_STATUS_APPROVED_FOR_PUBLISH
