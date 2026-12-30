"""The review of a found cover on Telegram, and the owner's taps.

Gherkin: tests/features/found_covers_ae0813.feature
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from urllib.parse import parse_qs
from uuid import UUID, uuid4

import httpx
import pytest
import respx

from rag_backend.modules.autopilot.application.owner_actions import (
    OwnerActionDeps,
    OwnerActionService,
)
from rag_backend.modules.autopilot.cover_constants import (
    ANSWER_COVER_NOT_NOW,
    COVER_REWORK_PHASE,
    TEXT_COVER_SWITCHING,
)
from rag_backend.modules.autopilot.domain.found_cover_offer import FoundCoverOffer
from rag_backend.modules.autopilot.domain.found_cover_state import CoverChoice
from rag_backend.modules.autopilot.domain.models import AutopilotRun, AutopilotRunState
from rag_backend.modules.autopilot.domain.notify import ReviewFacts, ReviewNotice
from rag_backend.modules.autopilot.infrastructure.cover_offers import (
    CoverFactsSources,
    CoverReviewFacts,
)
from rag_backend.modules.autopilot.infrastructure.telegram_notifier import (
    TelegramClientConfig,
    TelegramNotifier,
)
from tests.support.found_covers import CREDIT, Bot, run_of, topic
from tests.unit.modules.autopilot.test_autopilot_runner import _Recovery
from tests.unit.modules.autopilot.test_cover_flow_ae0418 import (
    _ByCarousel,
    _Facts,
    _NoSleep,
    _ok,
    _SavedCovers,
)
from tests.unit.modules.autopilot.test_cover_owner_actions_ae0418 import (
    _Choices,
    _Runs,
)
from tests.unit.modules.autopilot.test_owner_actions import (
    _Claims,
    _Clock,
    _Editorial,
    _Messenger,
    _Pending,
    _Release,
    _tap,
)

pytestmark = pytest.mark.unit
_S = AutopilotRunState
_CHAT = "42"
OFFER = FoundCoverOffer(
    kind="photo", photo=CREDIT, source="", other_photo=True, own_photo=False
)


@dataclass
class _Found:
    offers: FoundCoverOffer | None = OFFER
    chosen: list[CoverChoice] = field(default_factory=list)

    async def offer(self, run: AutopilotRun) -> None:
        del run

    async def found_offer(self, run: AutopilotRun) -> FoundCoverOffer | None:
        del run
        return self.offers

    async def choose(self, run: AutopilotRun, choice: CoverChoice) -> None:
        del run
        self.chosen.append(choice)


@dataclass
class _World:
    runs: _Runs
    found: _Found
    messenger: _Messenger = field(default_factory=_Messenger)

    async def tap(self, kind: str, actor: str = _CHAT) -> None:
        recovery = _Recovery(runs=self.runs)
        service = OwnerActionService(
            OwnerActionDeps(
                runs=self.runs,
                updates=_Claims(),
                pending=_Pending(),
                editorial=_Editorial(),
                release=_Release(),
                messenger=self.messenger,
                recovery=recovery,
                clock=_Clock(),
                owner_chat_id=_CHAT,
                covers=Bot(),
                cover_choices=_Choices(runs=self.runs),
                found_covers=self.found,
            )
        )
        await service.handle(_tap(1, f"ap:{kind}:{self.runs.run.run_id}", actor))
        await service.deliver()

    @property
    def answers(self) -> Sequence[str]:
        return [answer.text for answer in self.messenger.answers]


def _world(state: AutopilotRunState = _S.AWAITING_OWNER) -> _World:
    run = replace(run_of(topic(), state, "p-1"), cover_chosen=True)
    return _World(_Runs(run=run), _Found())


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("kind", "choice", "answer"),
    [
        ("fp", CoverChoice.PHOTO, "Slide 1: outra foto"),
        ("fd", CoverChoice.DESIGNED, "Slide 1: capa desenhada"),
        ("fo", CoverChoice.OWN, "Slide 1: sua foto"),
    ],
)
async def test_a_tap_asks_for_a_new_slide_one(
    kind: str, choice: CoverChoice, answer: str
) -> None:
    world = _world()
    world.found.offers = replace(OFFER, own_photo=True)
    await world.tap(kind)
    run = world.runs.run
    assert world.found.chosen == [choice]
    assert run.state is _S.REWORKING
    assert run.rework_phase == COVER_REWORK_PHASE
    assert not run.cover_chosen
    assert world.answers == [answer]
    assert world.messenger.edits[-1].text == TEXT_COVER_SWITCHING


# Scenario: A tap that comes too late changes nothing
@pytest.mark.asyncio
@pytest.mark.parametrize("state", [_S.PUBLISHED, _S.REWORKING, _S.GENERATING])
async def test_a_late_tap_changes_nothing(state: AutopilotRunState) -> None:
    world = _world(state)
    before = world.runs.run
    await world.tap("fp")
    assert world.runs.run == before
    assert world.found.chosen == []
    assert world.answers == [ANSWER_COVER_NOT_NOW]


@pytest.mark.asyncio
@pytest.mark.parametrize("offer", [None, OFFER])
async def test_a_button_that_is_not_there_changes_nothing(
    offer: FoundCoverOffer | None,
) -> None:
    world = _world()
    world.found.offers = offer
    await world.tap("fo")
    assert world.found.chosen == []
    assert world.runs.run.state is _S.AWAITING_OWNER
    assert world.answers == [ANSWER_COVER_NOT_NOW]


@pytest.mark.asyncio
async def test_somebody_else_cannot_tap() -> None:
    world = _world()
    await world.tap("fp", actor="7")
    assert world.found.chosen == []
    assert world.runs.run.state is _S.AWAITING_OWNER


def _facts(found: _Found) -> CoverReviewFacts:
    run = run_of(topic(), _S.AWAITING_OWNER, "p-1")
    base = ReviewFacts(title="t", caption="c", slide_paths=())
    return CoverReviewFacts(
        _Facts(facts=base),
        CoverFactsSources(
            runs=_ByCarousel(run=run), offers=found, saved=_SavedCovers()
        ),
    )


@pytest.mark.asyncio
async def test_a_found_cover_has_no_menu_of_saved_people() -> None:
    facts = await _facts(_Found()).load("p-1")
    assert facts is not None
    assert facts.found == OFFER
    assert not facts.cover_menu
    default = await _facts(_Found(offers=None)).load("p-1")
    assert default is not None
    assert default.found is None
    assert default.cover_menu


@pytest.mark.asyncio
async def test_the_message_has_the_credit_and_the_buttons(tmp_path: Path) -> None:
    slide = tmp_path / "slide_1.jpg"
    slide.write_bytes(b"\xff\xd8\xff" + b"x" * 8)
    notice = ReviewNotice(
        chat_id=_CHAT,
        run_id=UUID(int=uuid4().int),
        title="T",
        persona_score=80.0,
        sources_count=2,
        caption="Legenda",
        slide_paths=(str(slide),),
        prior_album_ids=(),
        found=replace(OFFER, for_company=True),
    )
    sender = TelegramNotifier(TelegramClientConfig(token="t", sleeper=_NoSleep()))
    with respx.mock(assert_all_called=True) as router:
        router.post(url__regex=r".+/sendPhoto$").mock(return_value=_ok(1))
        sent = router.post(url__regex=r".+/sendMessage$").mock(return_value=_ok(3))
        await sender.send_review(notice)
    request: httpx.Request = sent.calls[0].request
    form = parse_qs(request.content.decode())
    assert "Ana Reis · CC BY 4.0" in form["text"][0]
    assert "⚠️ Direitos" in form["text"][0]
    rows = json.loads(form["reply_markup"][0])["inline_keyboard"]
    texts = [row[0]["text"] for row in rows]
    assert texts[-2:] == ["🔎 Outra foto", "🎨 Capa desenhada"]
