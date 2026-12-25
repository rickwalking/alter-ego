"""The saved covers on Telegram: the button, the choice and the worker's step.

Gherkin: tests/features/saved_covers_ae0688.feature
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from io import BytesIO
from pathlib import Path
from uuid import UUID, uuid4

import httpx
import pytest
import respx
from PIL import Image

from rag_backend.domain.models.slide_cover import SlideCover
from rag_backend.modules.autopilot.application.runner import (
    AutopilotRunner,
    RunnerDependencies,
)
from rag_backend.modules.autopilot.constants import (
    GATE_FINAL_REVIEW,
    PHASE_STATUS_APPROVED,
    PHASE_STATUS_AWAITING,
)
from rag_backend.modules.autopilot.cover_constants import (
    ANSWER_COVER_NOT_NOW,
    REASON_COVER_MISSING,
    TEXT_COVER_SWITCHING,
    TEXT_REVIEW_RESENDING,
)
from rag_backend.modules.autopilot.domain.cover_ports import (
    CoverSwitchCommand,
    CoverSwitchStatus,
)
from rag_backend.modules.autopilot.domain.gate import GateSnapshot
from rag_backend.modules.autopilot.domain.messages import InlineKeyboard
from rag_backend.modules.autopilot.domain.models import AutopilotRunState
from rag_backend.modules.autopilot.domain.owner_ports import OwnerAlbum, OwnerText
from rag_backend.modules.autopilot.domain.saved_cover import (
    SavedCoverFile,
    SavedCoverMenu,
    cover_token,
    parse_saved_cover_callback,
    with_saved_covers_row,
)
from rag_backend.modules.autopilot.infrastructure.telegram_reply import (
    ReplyClientConfig,
    TelegramOwnerMessenger,
)
from rag_backend.modules.autopilot.notify_constants import CALLBACK_DATA_MAX_BYTES
from rag_backend.modules.autopilot.saved_cover_constants import (
    ANSWER_CHOOSE_COVER,
    ANSWER_COVER_GONE,
    ANSWER_MY_PHOTO,
    ANSWER_SAVED_COVER,
    BUTTON_CHANGE_COVER,
    BUTTON_MY_PHOTO,
    SAVED_COVER_REWORK_PHASE,
    TEXT_CHOOSE_COVER,
    TEXT_ONLY_PHOTO,
)
from tests.unit.modules.autopilot.project_inputs_fake import FakeProjectInputs
from tests.unit.modules.autopilot.test_autopilot_runner import (
    _Editorial,
    _Notices,
    _Recovery,
    _run,
    _Runs,
    _topic,
)
from tests.unit.modules.autopilot.test_cover_flow_ae0418 import _Offers, _Switcher
from tests.unit.modules.autopilot.test_cover_owner_actions_ae0418 import (
    _answers,
    _tap_cover,
    _World,
    _world,
)
from tests.unit.modules.autopilot.test_owner_actions import (
    _tap,
)

pytestmark = pytest.mark.unit

_S = AutopilotRunState
_CHOSEN = SlideCover(asset_id=uuid4(), kind="ai_image", staged_path="c.webp")


def _files(count: int) -> tuple[SavedCoverFile, ...]:
    return tuple(
        SavedCoverFile(asset_id=uuid4(), path=f"/{number}.webp")
        for number in range(count)
    )


@dataclass
class _Shelf:
    found: SavedCoverMenu = field(default_factory=SavedCoverMenu)
    cover: SlideCover | None = None
    asked: list[tuple[str, UUID]] = field(default_factory=list)

    async def menu(self, project_id: str) -> SavedCoverMenu:
        del project_id
        return self.found

    async def slide_cover(self, project_id: str, asset_id: UUID) -> SlideCover | None:
        self.asked.append((project_id, asset_id))
        return self.cover


@pytest.fixture
def albums(monkeypatch: pytest.MonkeyPatch) -> list[OwnerAlbum]:
    """The albums a world's messenger sent."""
    from tests.unit.modules.autopilot import test_owner_actions

    sent: list[OwnerAlbum] = []

    async def _show(
        messenger: test_owner_actions._Messenger, album: OwnerAlbum
    ) -> None:
        sent.append(album)
        await messenger.tell(album.then)

    monkeypatch.setattr(test_owner_actions._Messenger, "show", _show, raising=False)
    return sent


def _review(
    shelf: _Shelf | None, state: AutopilotRunState = _S.AWAITING_OWNER
) -> _World:
    world = _world(state, project="p-1")
    world.service._deps = replace(world.service._deps, saved_covers=shelf)
    return world


async def _pick(world: _World, token: str) -> None:
    run_id = world.runs.run.run_id
    await world.service.handle(_tap(1, f"ap:sp:{run_id}:{token}"))
    await world.service.deliver()


def _texts(keyboard: InlineKeyboard | None) -> list[list[str]]:
    assert keyboard is not None
    return [[button.text for button in row] for row in keyboard.rows]


# Scenario: A few covers at a time
async def test_the_choice_shows_a_few_numbered_covers(
    albums: list[OwnerAlbum],
) -> None:
    menu = SavedCoverMenu(covers=_files(7), photo_back=True)
    world = _review(_Shelf(menu))

    await _tap_cover(world, "sc")

    assert _answers(world) == [ANSWER_CHOOSE_COVER]
    assert [album.paths for album in albums] == [
        tuple(cover.path for cover in menu.covers[:5])
    ]
    (message,) = world.messenger.texts
    assert message.text == TEXT_CHOOSE_COVER
    assert _texts(message.keyboard) == [["1", "2", "3", "4", "5"], [BUTTON_MY_PHOTO]]
    assert message.keyboard is not None
    buttons = message.keyboard.rows[0]
    parsed = parse_saved_cover_callback(buttons[1].callback_data)
    assert parsed is not None
    assert menu.named(parsed.token) == menu.covers[1]
    assert all(
        len(button.callback_data.encode()) <= CALLBACK_DATA_MAX_BYTES
        for button in buttons
    )
    assert world.runs.run.state is _S.AWAITING_OWNER


# Scenario: Go back to the library photo
async def test_only_the_photo_is_left(albums: list[OwnerAlbum]) -> None:
    world = _review(_Shelf(SavedCoverMenu(photo_back=True)))

    await _tap_cover(world, "sc")

    (message,) = world.messenger.texts
    assert (message.text, albums) == (TEXT_ONLY_PHOTO, [])
    assert _texts(message.keyboard) == [[BUTTON_MY_PHOTO]]


# Scenario: Reuse a cover on Telegram
async def test_a_pick_queues_the_cover_for_the_worker() -> None:
    menu = SavedCoverMenu(covers=_files(2))
    world = _review(_Shelf(menu))
    world.runs.run = replace(world.runs.run, cover_chosen=True)

    await _pick(world, cover_token(menu.covers[1]))

    assert _answers(world) == [ANSWER_SAVED_COVER]
    assert world.messenger.edits[-1].text == TEXT_COVER_SWITCHING
    run = world.runs.run
    assert (run.state, run.cover_chosen) == (_S.REWORKING, False)
    assert (run.rework_phase, run.rework_feedback) == (
        SAVED_COVER_REWORK_PHASE,
        str(menu.covers[1].asset_id),
    )


# Scenario: Go back to the library photo
async def test_the_photo_is_queued_too() -> None:
    world = _review(_Shelf(SavedCoverMenu(photo_back=True)))

    await _tap_cover(world, "so")

    assert _answers(world) == [ANSWER_MY_PHOTO]
    run = world.runs.run
    assert (run.rework_phase, run.rework_feedback) == (SAVED_COVER_REWORK_PHASE, "")


# Scenario: A forged Telegram choice changes nothing
@pytest.mark.parametrize(("kind", "token"), [("sp", "0" * 12), ("so", ""), ("sc", "")])
async def test_a_choice_that_is_not_offered_changes_nothing(
    kind: str, token: str
) -> None:
    covers = _files(1) if kind == "sp" else ()
    world = _review(_Shelf(SavedCoverMenu(covers=covers)))

    suffix = f":{token}" if token else ""
    data = f"ap:{kind}:{world.runs.run.run_id}{suffix}"
    await world.service.handle(_tap(1, data))
    await world.service.deliver()

    assert _answers(world) == [ANSWER_COVER_GONE]
    assert world.runs.run.state is _S.AWAITING_OWNER
    assert world.runs.run.rework_phase is None


# Scenario: A forged Telegram choice changes nothing
@pytest.mark.parametrize("state", [_S.SCHEDULED, _S.PUBLISHED, _S.REWORKING])
async def test_a_run_that_is_not_waiting_is_refused(state: AutopilotRunState) -> None:
    menu = SavedCoverMenu(covers=_files(1))
    world = _review(_Shelf(menu), state)

    await _pick(world, cover_token(menu.covers[0]))

    assert _answers(world) == [ANSWER_COVER_NOT_NOW]
    assert world.runs.run.state is state


async def test_without_a_library_the_tap_is_refused() -> None:
    world = _review(None)
    await _tap_cover(world, "sc")
    assert _answers(world) == [ANSWER_COVER_NOT_NOW]


async def test_a_run_taken_by_another_step_is_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    menu = SavedCoverMenu(covers=_files(1))
    world = _review(_Shelf(menu))

    async def _lost(_run_id: UUID, _step: object) -> bool:
        return False

    monkeypatch.setattr(world.service, "_apply", _lost)
    await _pick(world, cover_token(menu.covers[0]))

    assert _answers(world) == [ANSWER_COVER_NOT_NOW]
    assert world.runs.run.rework_phase is None


# Scenario: A forged Telegram choice changes nothing
@pytest.mark.parametrize(
    "data",
    [
        "ap:sp:{run}",
        "ap:sc:{run}:0123456789ab",
        "ap:so:{run}:0123456789ab",
        "ap:sp:{run}:XYZ",
        "ap:sp:not-a-run:0123456789ab",
        "ap:cv:{run}",
    ],
)
def test_malformed_buttons_are_not_ours(data: str) -> None:
    assert parse_saved_cover_callback(data.format(run=uuid4())) is None


# Scenario: The review offers the saved covers only when there are some
def test_the_review_button() -> None:
    run_id = uuid4()
    assert with_saved_covers_row(
        InlineKeyboard(rows=()), run_id, offered=False
    ) == InlineKeyboard(rows=())
    offered = with_saved_covers_row(InlineKeyboard(rows=()), run_id, offered=True)
    assert _texts(offered) == [[BUTTON_CHANGE_COVER]]


def _reworking(chosen: str) -> _Runs:
    run = replace(
        _run(_S.REWORKING, project_id="p-1"),
        rework_phase=SAVED_COVER_REWORK_PHASE,
        rework_feedback=chosen,
    )
    return _Runs(run=run, topic=_topic(run.topic_candidate_id))


class _Gate(_Editorial):
    """A final review with the given approval state."""

    def __init__(self, status: str) -> None:
        super().__init__(phase=GATE_FINAL_REVIEW)
        self._status = status

    async def read_gate(self, project_id: str) -> GateSnapshot:
        return replace(await super().read_gate(project_id), phase_status=self._status)


async def _worked(
    runs: _Runs, shelf: _Shelf | None, status: str = PHASE_STATUS_AWAITING
) -> tuple[_Switcher, _Notices]:
    switcher, notices = _Switcher(status=CoverSwitchStatus.SWITCHED), _Notices()
    await AutopilotRunner(
        RunnerDependencies(
            runs=runs,
            topics=runs,
            editorial=_Gate(status),
            notices=notices,
            recovery=_Recovery(runs=runs),
            owner_user_id="owner-1",
            inputs=FakeProjectInputs(),
            covers=_Offers(),
            saved_covers=shelf,
            cover_switch=switcher,
        )
    ).tick()
    return switcher, notices


# Scenario: Reuse a cover on Telegram
async def test_the_worker_switches_and_sends_a_new_review() -> None:
    runs, shelf = _reworking(str(_CHOSEN.asset_id)), _Shelf(cover=_CHOSEN)

    switcher, notices = await _worked(runs, shelf)

    assert shelf.asked == [("p-1", _CHOSEN.asset_id)]
    assert switcher.commands == [
        CoverSwitchCommand(project_id="p-1", expected_version=4, cover=_CHOSEN)
    ]
    assert (runs.run.state, runs.run.rework_phase) == (_S.AWAITING_OWNER, None)
    assert len(notices.events) == 1


# Scenario: Reuse a cover on Telegram
async def test_a_choice_made_before_a_website_approval_still_applies() -> None:
    runs, shelf = _reworking(str(_CHOSEN.asset_id)), _Shelf(cover=_CHOSEN)
    switcher, _ = await _worked(runs, shelf, PHASE_STATUS_APPROVED)
    assert len(switcher.commands) == 1


# Scenario: Go back to the library photo
async def test_the_worker_goes_back_to_the_photo() -> None:
    switcher, _ = await _worked(_reworking(""), _Shelf(cover=_CHOSEN))
    assert [command.cover for command in switcher.commands] == [None]


# Scenario: A forged Telegram choice changes nothing
@pytest.mark.parametrize("shelf", [_Shelf(cover=None), None])
async def test_a_cover_that_left_the_library_changes_nothing(
    shelf: _Shelf | None,
) -> None:
    runs = _reworking(str(uuid4()))

    switcher, notices = await _worked(runs, shelf)

    assert (switcher.commands, notices.events) == ([], [])
    assert runs.run.state is _S.AWAITING_OWNER
    assert runs.run.state_reason == REASON_COVER_MISSING


# Scenario: An approval of the old review is refused
async def test_the_old_review_cannot_approve_the_new_cover(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from tests.unit.modules.autopilot import test_owner_actions as actions
    from tests.unit.modules.autopilot.test_review_revision_ae0594 import _at_version

    world = actions._world()
    _at_version(monkeypatch, world.editorial, 5)

    await actions._handle(
        world, replace(_tap(1, actions._action("pubnow", world)), message_id=9)
    )

    assert world.editorial.resumes == []
    assert world.release.ids == []
    assert world.messenger.edits[-1].text == TEXT_REVIEW_RESENDING


def _webp(folder: Path, name: str) -> str:
    buffer = BytesIO()
    Image.new("RGB", (1080, 1350), (1, 2, 3)).save(buffer, format="WEBP")
    path = folder / name
    path.write_bytes(buffer.getvalue())
    return str(path)


def _message(request: httpx.Request) -> object:
    assert request.url.path.endswith("/sendMessage")
    return json.loads(request.content)["text"]


async def _sent(paths: tuple[str, ...], status: int = 200) -> list[httpx.Request]:
    """The requests of one album; ``status`` is Telegram's answer to its pictures."""
    with respx.mock(assert_all_called=False) as router:
        route = router.route(host="api.telegram.org").mock(
            side_effect=lambda request: httpx.Response(
                200 if request.url.path.endswith("/sendMessage") else status
            )
        )
        async with httpx.AsyncClient() as client:
            messenger = TelegramOwnerMessenger(
                ReplyClientConfig(token="t", client=client)
            )
            await messenger.show(
                OwnerAlbum(
                    chat_id="42",
                    paths=paths,
                    caption="Capa {number}",
                    then=OwnerText(chat_id="42", text="buttons"),
                    otherwise=OwnerText(chat_id="42", text="failed"),
                )
            )
        return [call.request for call in route.calls]


# Scenario: A few covers at a time
async def test_the_album_is_uploaded_as_numbered_photos(tmp_path: Path) -> None:
    paths = tuple(_webp(tmp_path, f"{number}.webp") for number in range(2))

    request, after = await _sent(paths)

    assert request.url.path.endswith("/sendMediaGroup")
    body = request.content
    assert b"Capa 1" in body
    assert b"Capa 2" in body
    assert body.count(b"image/jpeg") == 2
    assert _message(after) == "buttons"


# Scenario: A few covers at a time
async def test_a_lone_cover_is_one_photo(tmp_path: Path) -> None:
    request, after = await _sent((_webp(tmp_path, "one.webp"),))
    assert request.url.path.endswith("/sendPhoto")
    assert b"Capa 1" in request.content
    assert _message(after) == "buttons"


# Scenario: The pictures of the saved covers cannot be sent
# (tests/features/saved_covers_follow_ups_ae0702.feature)
async def test_an_unreadable_cover_sends_only_the_failure(tmp_path: Path) -> None:
    (only,) = await _sent((str(tmp_path / "gone.webp"),))
    assert _message(only) == "failed"


# Scenario: The pictures of the saved covers cannot be sent
@pytest.mark.parametrize("count", [1, 3])
async def test_refused_pictures_send_no_buttons(tmp_path: Path, count: int) -> None:
    paths = tuple(_webp(tmp_path, f"{number}.webp") for number in range(count))
    _, after = await _sent(paths, status=400)
    assert _message(after) == "failed"


# Scenario: The pictures of the saved covers cannot be sent
async def test_the_failure_is_an_existing_message_without_buttons(
    albums: list[OwnerAlbum],
) -> None:
    world = _review(_Shelf(SavedCoverMenu(covers=_files(2), photo_back=True)))

    await _tap_cover(world, "sc")

    (album,) = albums
    assert (album.otherwise.text, album.otherwise.keyboard) == (
        ANSWER_COVER_NOT_NOW,
        None,
    )
