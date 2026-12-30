"""Owner taps on "Outra foto", "Capa desenhada" and "Minha foto" (ADR-0043).

A tap at the review keeps the choice and moves the run to ``reworking``; the worker tick
finds or draws the cover, renders slide 1 again and sends a new review. A button the
review no longer has, or a run in any other state, changes nothing.
"""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from rag_backend.modules.autopilot.application.owner_steps import (
    COVER_STEP,
    OwnerStep,
)
from rag_backend.modules.autopilot.cover_constants import (
    ANSWER_COVER_NOT_NOW,
    COVER_REWORK_PHASE,
    TEXT_COVER_SWITCHING,
)
from rag_backend.modules.autopilot.domain.cover_ports import (
    CoverChoiceCommand,
    CoverChoiceStore,
)
from rag_backend.modules.autopilot.domain.found_cover_offer import (
    FoundCoverOffer,
    is_offered,
    parse_found_cover_tap,
)
from rag_backend.modules.autopilot.domain.found_cover_state import CoverChoice
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
)
from rag_backend.modules.autopilot.domain.recovery import ReworkIntent, RunRecoveryStore
from rag_backend.modules.autopilot.domain.webhook_update import WebhookUpdate
from rag_backend.modules.autopilot.found_cover_constants import (
    ANSWER_DESIGNED,
    ANSWER_OTHER_PHOTO,
    ANSWER_OWN_PHOTO,
)

_ANSWERS = {
    CoverChoice.PHOTO: ANSWER_OTHER_PHOTO,
    CoverChoice.DESIGNED: ANSWER_DESIGNED,
    CoverChoice.OWN: ANSWER_OWN_PHOTO,
}


class FoundCoverChoices(Protocol):
    """The found cover of a run: what may change, and the owner's choice."""

    async def found_offer(self, run: AutopilotRun) -> FoundCoverOffer | None:
        """What the review offers; None for a run without a found cover."""
        ...

    async def choose(self, run: AutopilotRun, choice: CoverChoice) -> None:
        """Keep the owner's choice."""
        ...


class _Deps(Protocol):
    @property
    def recovery(self) -> RunRecoveryStore: ...

    @property
    def cover_choices(self) -> CoverChoiceStore | None: ...

    @property
    def found_covers(self) -> FoundCoverChoices | None: ...


class FoundCoverHost(Protocol):
    """What these taps need from ``OwnerActionService``."""

    @property
    def _deps(self) -> _Deps: ...

    async def _answer(self, update: WebhookUpdate, text: str) -> None: ...

    async def _finish(self, update: WebhookUpdate, answer: str, text: str) -> None: ...

    async def _awaiting(self, run_id: UUID) -> AutopilotRun | None: ...

    async def _apply(self, run_id: UUID, step: OwnerStep) -> bool: ...


async def found_cover_tap(host: FoundCoverHost, update: WebhookUpdate) -> bool:
    """Handle a found-cover button. False when ``update`` is not one."""
    tap = parse_found_cover_tap(update.data)
    if tap is None:
        return False
    run, covers = await host._awaiting(tap.run_id), host._deps.found_covers
    offer = await covers.found_offer(run) if run and covers else None
    if run is None or covers is None or offer is None:
        await host._answer(update, ANSWER_COVER_NOT_NOW)
        return True
    if not is_offered(offer, tap.choice) or not await host._apply(
        run.run_id, COVER_STEP
    ):
        await host._answer(update, ANSWER_COVER_NOT_NOW)
        return True
    await covers.choose(run, tap.choice)
    await _drop_bot_choice(host, run.run_id)
    await host._deps.recovery.queue_rework(
        ReworkIntent(run_id=run.run_id, phase=COVER_REWORK_PHASE, feedback="")
    )
    await host._finish(update, _ANSWERS[tap.choice], TEXT_COVER_SWITCHING)
    return True


async def _drop_bot_choice(host: FoundCoverHost, run_id: UUID) -> None:
    """Slide 1 no longer shows the cover GrokBot sent."""
    choices = host._deps.cover_choices
    if choices is None:
        return
    await choices.set_cover_choice(
        CoverChoiceCommand(
            run_id=run_id, expected=AutopilotRunState.REWORKING, chosen=False
        )
    )


__all__ = ["FoundCoverChoices", "FoundCoverHost", "found_cover_tap"]
