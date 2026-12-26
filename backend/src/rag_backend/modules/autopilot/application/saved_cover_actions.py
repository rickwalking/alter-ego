"""Owner taps that put a saved cover on slide 1 at the Telegram review.

Opening the choice changes nothing. Picking a cover, or going back to the library
photo, moves the run to ``reworking`` with the choice queued; the worker tick checks
the cover again, re-renders slide 1 and sends a new review, so an approval of the old
one is refused. A cover that is hidden, another company's or unknown is not offered,
so a tap that names one changes nothing.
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
    TEXT_COVER_SWITCHING,
)
from rag_backend.modules.autopilot.domain.cover_ports import (
    CoverChoiceCommand,
    CoverChoiceStore,
)
from rag_backend.modules.autopilot.domain.models import (
    AutopilotRun,
    AutopilotRunState,
)
from rag_backend.modules.autopilot.domain.owner_ports import OwnerAlbum, OwnerText
from rag_backend.modules.autopilot.domain.ports import AutopilotRunRepository
from rag_backend.modules.autopilot.domain.recovery import ReworkIntent, RunRecoveryStore
from rag_backend.modules.autopilot.domain.saved_cover import (
    SavedCoverCallback,
    SavedCoverMenu,
    SavedCoverShelf,
    parse_saved_cover_callback,
    saved_cover_keyboard,
)
from rag_backend.modules.autopilot.domain.webhook_update import WebhookUpdate
from rag_backend.modules.autopilot.saved_cover_constants import (
    ANSWER_CHOOSE_COVER,
    ANSWER_COVER_GONE,
    ANSWER_MY_PHOTO,
    ANSWER_SAVED_COVER,
    CAPTION_SAVED_COVER,
    KIND_COVERS_OPEN,
    KIND_PHOTO_BACK,
    SAVED_COVER_REWORK_PHASE,
    TEXT_CHOOSE_COVER,
    TEXT_ONLY_PHOTO,
)


class _SavedCoverDeps(Protocol):
    @property
    def runs(self) -> AutopilotRunRepository: ...

    @property
    def recovery(self) -> RunRecoveryStore: ...

    @property
    def cover_choices(self) -> CoverChoiceStore | None: ...

    @property
    def saved_covers(self) -> SavedCoverShelf | None: ...


class _Replies(Protocol):
    async def show(self, command: OwnerAlbum) -> None: ...

    async def tell(self, command: OwnerText) -> None: ...


class SavedCoverHost(Protocol):
    """What these taps need from ``OwnerActionService``."""

    @property
    def _deps(self) -> _SavedCoverDeps: ...

    @property
    def _replies(self) -> _Replies: ...

    async def _answer(self, update: WebhookUpdate, text: str) -> None: ...

    async def _finish(self, update: WebhookUpdate, answer: str, text: str) -> None: ...

    async def _awaiting(self, run_id: UUID) -> AutopilotRun | None: ...

    async def _apply(self, run_id: UUID, step: OwnerStep) -> bool: ...


async def saved_cover_tap(host: SavedCoverHost, update: WebhookUpdate) -> bool:
    """Handle a saved-cover button. False when ``update`` is not one."""
    parsed = parse_saved_cover_callback(update.data)
    if parsed is None:
        return False
    run = await host._awaiting(parsed.run_id)
    shelf = host._deps.saved_covers
    if run is None or shelf is None:
        await host._answer(update, ANSWER_COVER_NOT_NOW)
        return True
    menu = await shelf.menu(run.carousel_project_id or "")
    if parsed.kind == KIND_COVERS_OPEN:
        await _open(host, update, menu)
        return True
    await _choose(host, update, (parsed, menu))
    return True


async def _open(
    host: SavedCoverHost, update: WebhookUpdate, menu: SavedCoverMenu
) -> None:
    """Send the covers as numbered photos, then their buttons.

    Without the pictures the numbers say nothing, so the owner is told instead.
    """
    parsed = parse_saved_cover_callback(update.data)
    if parsed is None or menu.is_empty:
        await host._answer(update, ANSWER_COVER_GONE)
        return
    await host._answer(update, ANSWER_CHOOSE_COVER)
    choice = OwnerText(
        chat_id=update.chat_id,
        text=TEXT_CHOOSE_COVER if menu.shown else TEXT_ONLY_PHOTO,
        keyboard=saved_cover_keyboard(parsed.run_id, menu),
    )
    if not menu.shown:
        await host._replies.tell(choice)
        return
    await host._replies.show(
        OwnerAlbum(
            chat_id=update.chat_id,
            paths=tuple(cover.path for cover in menu.shown),
            caption=CAPTION_SAVED_COVER,
            then=choice,
            otherwise=OwnerText(chat_id=update.chat_id, text=ANSWER_COVER_NOT_NOW),
        )
    )


async def _choose(
    host: SavedCoverHost,
    update: WebhookUpdate,
    choice: tuple[SavedCoverCallback, SavedCoverMenu],
) -> None:
    """Queue the change of slide 1; the worker tick applies it."""
    parsed, menu = choice
    if parsed.kind == KIND_PHOTO_BACK:
        chosen, answer = ("" if menu.photo_back else None), ANSWER_MY_PHOTO
    else:
        cover = menu.named(parsed.token)
        chosen = None if cover is None else str(cover.asset_id)
        answer = ANSWER_SAVED_COVER
    if chosen is None:
        await host._answer(update, ANSWER_COVER_GONE)
        return
    if not await host._apply(parsed.run_id, COVER_STEP):
        await host._answer(update, ANSWER_COVER_NOT_NOW)
        return
    await _drop_grok_choice(host, parsed.run_id)
    await host._deps.recovery.queue_rework(
        ReworkIntent(
            run_id=parsed.run_id, phase=SAVED_COVER_REWORK_PHASE, feedback=chosen
        )
    )
    await host._finish(update, answer, TEXT_COVER_SWITCHING)


async def _drop_grok_choice(host: SavedCoverHost, run_id: UUID) -> None:
    """Slide 1 no longer shows the cover GrokBot sent, so the review offers it again."""
    choices = host._deps.cover_choices
    if choices is None:
        return
    await choices.set_cover_choice(
        CoverChoiceCommand(
            run_id=run_id, expected=AutopilotRunState.REWORKING, chosen=False
        )
    )


__all__ = ["SavedCoverHost", "saved_cover_tap"]
