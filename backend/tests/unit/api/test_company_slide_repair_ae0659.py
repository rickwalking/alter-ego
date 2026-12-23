"""The fix button on a company's carousel held by its voice score.

Gherkin: tests/features/beta_rehearsal_ae0659.feature
"""

from __future__ import annotations

import asyncio
import copy
import json
from collections.abc import Callable, Iterator
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from rag_backend.api.routes.carousels.deps import CarouselRepairRouteDeps
from rag_backend.api.routes.carousels.repair import repair_carousel
from rag_backend.api.schemas.carousel_repair import CarouselRepairResponse
from rag_backend.application.services.carousel import carousel_repair_service
from rag_backend.application.services.carousel.carousel_repair_service import (
    CarouselRepairDeps,
    CarouselRepairService,
)
from rag_backend.application.services.carousel.claims_approval import (
    written_by_person,
)
from rag_backend.application.services.carousel.company_slide_repair import (
    CompanySlideRepairDeps,
)
from rag_backend.application.services.carousel.editorial_workflow_service import (
    EditorialWorkflowService,
)
from rag_backend.application.services.carousel.persona_slide_scoring import (
    VOICE_TEXT_FINGERPRINT_KEY,
    person_mark,
    text_fingerprint,
    voice_text,
)
from rag_backend.domain.constants.carousel_conflicts import (
    CONFLICT_CODE_VERSION_CONFLICT,
)
from rag_backend.domain.constants.carousel_repair import (
    REPAIR_STATUS_NOOP,
    REPAIR_STATUS_REPAIRED,
)
from rag_backend.domain.constants.persona import PERSON_TEXT_KEY
from rag_backend.domain.models.carousel import CarouselStatus
from rag_backend.domain.models.carousel_conflict import CarouselConflictError
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.external import chat_model_factory
from rag_backend.modules.business_profile import deployed_profile
from rag_backend.modules.business_profile.domain.snapshot import freeze
from rag_backend.modules.editorial.infrastructure import carousel_slide_fix
from rag_backend.modules.editorial.infrastructure import company_slide_fix as company
from rag_backend.modules.editorial.infrastructure.pov_inputs import PovInputsAcl
from tests.unit.application.content_gate_fixtures_ae0392 import GateSeed, seed_gate
from tests.unit.application.owner_autofix_fixtures_ae0367 import (
    LOCK_VERSION,
    FakeChatModel,
    build_engine,
)
from tests.unit.llm_fakes_ae0391 import FakeChat
from tests.unit.modules.business_profile.profile_support import INSURANCE_KEY

pytestmark = [
    pytest.mark.unit,
    pytest.mark.asyncio,
    pytest.mark.usefixtures("no_outbox_relay"),
]

_ACCESS = (
    "rag_backend.api.routes.carousels.repair.get_carousel_project_for_workflow_user"
)
_REWRITTEN = "O contrato diz quem recebe e em quanto tempo o valor chega."
_VOICE = "voice_score_low"
_FIRST_NOTE = "Troque capital por valor"
_SECOND_NOTE = "Troque prazo prescricional por prazo legal"
_BANNED = "sem complicação"
_SCORE_KEYS = (
    "tone_match",
    "sentence_structure_match",
    "opinion_strength",
    "originality",
    "human_authenticity",
    "overall",
)


def _replies(score: int, asked: list[str]) -> Callable[[str], str]:
    """The rewriter's slide, or the judge's ``score`` for it.

    ``asked`` gets every prompt of the rewriter.
    """
    rewrite = json.dumps({"pt": {"body": _REWRITTEN}})
    verdict = json.dumps({
        **dict.fromkeys(_SCORE_KEYS, score),
        "suggestions": [_SECOND_NOTE],
    })

    def reply(prompt: str) -> str:
        if "Score how well" in prompt:
            return verdict
        asked.append(prompt)
        return rewrite

    return reply


@pytest.fixture
def company_deployment(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("BUSINESS_PROFILE_KEY", INSURANCE_KEY)
    monkeypatch.setenv("BUSINESS_PROFILE_ALLOW_DRAFT", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def models(monkeypatch: pytest.MonkeyPatch) -> Callable[[int], list[str]]:
    """Every model role answers with a rewrite, and the judge with one score."""

    def install(score: int) -> list[str]:
        asked: list[str] = []

        def _build(settings: object, role: str | None = None) -> FakeChat:
            del settings, role
            return FakeChat(reply=_replies(score, asked))

        async def _persona(self: PovInputsAcl, project: str) -> PersonaProfile:
            del self, project
            return PersonaProfile(name="Seguros de Vida")

        monkeypatch.setattr(chat_model_factory, "build_chat_model", _build)
        monkeypatch.setattr(PovInputsAcl, "project_persona", _persona)
        return asked

    return install


class _Deck:
    """One stored carousel whose third slide is under the voice floor."""

    def __init__(self, db: AsyncSession, engine: EditorialWorkflowService) -> None:
        self.db = db
        self.engine = engine
        self.project_id = ""

    async def seed(self, phase: str, *, signed: bool) -> None:
        self.project_id = await seed_gate(self.engine, self.db, GateSeed(phase=phase))
        await self.engine.update_workflow_state(
            self.project_id,
            {
                "persona_scores": {
                    "slide_3": {"overall": 55.0, "suggestions": [_FIRST_NOTE]}
                }
            },
        )
        project = await self.project()
        project.status = CarouselStatus.PENDING.value
        project.current_phase = phase
        if signed:
            profile = deployed_profile()
            project.business_profile_key = profile.key
            project.business_profile_snapshot = freeze(profile)
        await self.db.commit()

    async def project(self) -> CarouselProjectModel:
        project = await self.db.get(CarouselProjectModel, self.project_id)
        assert project is not None
        return project

    async def click(self) -> CarouselRepairResponse:
        """What the button's request does."""
        deps = CarouselRepairRouteDeps(
            db=self.db,
            service=CarouselRepairService(
                CarouselRepairDeps(
                    db=self.db,
                    workflow_service=self.engine,
                    repo=PostgresCarouselRepository(self.db),
                )
            ),
            company=CompanySlideRepairDeps(db=self.db, workflow=self.engine),
        )
        with patch(_ACCESS, AsyncMock(return_value=await self.project())):
            return await repair_carousel(
                UUID(self.project_id), deps, MagicMock(id="editor")
            )

    async def state(self) -> dict[str, object]:
        state = await self.engine.get_workflow_state(self.project_id)
        assert state is not None
        return dict(state)

    async def ban(self, *phrases: str, allowed: str = "") -> None:
        """The profile bans every phrase; slide 3 has them all but ``allowed``."""
        state = await self.engine.get_workflow_state(self.project_id)
        assert state is not None
        slides = copy.deepcopy(state["localized_slides"])
        text = " e ".join(each for each in phrases if each != allowed)
        slides[2]["presentation_pt"]["body"] = f"O contrato explica tudo {text}."
        await self.engine.update_workflow_state(
            self.project_id,
            {
                "localized_slides": slides,
                "persona_scores": {"slide_3": {"overall": 90.0}},
                "claim_rules": {
                    "blocks_slop": True,
                    "forbidden_phrases": list(phrases),
                },
            },
        )

    async def body(self) -> str:
        state = await self.engine.get_workflow_state(self.project_id)
        assert state is not None
        return str(state["localized_slides"][2]["presentation_pt"]["body"])

    async def score(self) -> object:
        state = await self.engine.get_workflow_state(self.project_id)
        assert state is not None
        return state["persona_scores"]["slide_3"]["overall"]


@pytest.fixture
def deck(
    db_session: AsyncSession, test_engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch
) -> _Deck:
    """The lock needs the engine, which a session bound to a connection hides."""
    monkeypatch.setattr(
        carousel_repair_service, "engine_from_session", lambda _db: test_engine
    )
    return _Deck(db_session, build_engine(FakeChatModel()))


@pytest.mark.usefixtures("company_deployment")
class TestCompanyDeck:
    async def test_a_low_voice_score_is_fixed(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: The fix button rewrites a slide the voice check holds"""
        models(90)
        await deck.seed("content", signed=True)

        answer = await deck.click()

        assert answer.status == REPAIR_STATUS_REPAIRED
        assert [
            (d.slide_index, d.repaired_codes, d.remaining_codes)
            for d in answer.repaired
        ] == [(3, [_VOICE], [])]
        assert answer.validation.blocking is False
        assert await deck.body() == _REWRITTEN
        assert await deck.score() == 90
        assert (await deck.project()).lock_version == LOCK_VERSION + 1

    async def test_the_review_is_open_again_after_the_fix(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: The fixed carousel can be approved"""
        asked = models(90)
        await deck.seed("content", signed=True)
        await deck.engine.update_workflow_state(
            deck.project_id,
            {"content_artifacts_parked": True, "phase_status": "approved"},
        )

        await deck.click()

        state = await deck.engine.get_workflow_state(deck.project_id)
        assert state is not None
        assert (state["current_phase"], state["phase_status"]) == (
            "content",
            "awaiting_human",
        )
        assert await deck.body() == _REWRITTEN
        assert len(asked) == 1
        assert (await deck.project()).lock_version == LOCK_VERSION + 2

    async def test_a_banned_phrase_is_rewritten(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: The fix button rewrites a slide the profile's rules hold"""
        asked = models(90)
        await deck.seed("content", signed=True)
        await deck.ban(_BANNED)

        answer = await deck.click()

        assert [(d.slide_index, d.remaining_codes) for d in answer.repaired] == [
            (3, [])
        ]
        assert _BANNED in asked[0]
        assert await deck.body() == _REWRITTEN
        assert answer.validation.blocking is False

    async def test_a_rewrite_that_breaks_a_rule_is_not_saved(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: A rewrite breaks a rule of the profile"""
        models(90)
        await deck.seed("content", signed=True)
        await deck.ban("em quanto tempo")
        before = await deck.body()

        answer = await deck.click()

        assert answer.status == REPAIR_STATUS_NOOP
        assert [d.repaired for d in answer.repaired] == [False]
        assert answer.repaired[0].remaining_codes
        assert await deck.body() == before

    async def test_fewer_broken_rules_do_not_excuse_a_new_one(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: A rewrite breaks a rule of the profile"""
        asked = models(90)
        await deck.seed("content", signed=True)
        used = "em quanto tempo"
        await deck.ban(_BANNED, "sem enrolação", used, allowed=used)
        before = await deck.body()

        answer = await deck.click()

        assert answer.status == REPAIR_STATUS_NOOP
        assert await deck.body() == before
        assert [used in prompt for prompt in asked] == [False, True]

    async def test_a_missing_score_does_not_hold_a_slide_that_passed(
        self,
        deck: _Deck,
        models: Callable[[int], list[str]],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Scenario: The judge gives no score for a slide that had a good one"""
        models(90)
        await deck.seed("content", signed=True)
        await deck.ban(_BANNED)

        async def _silent(self: carousel_slide_fix._PersonaScorer, text: str) -> None:
            del self, text

        monkeypatch.setattr(carousel_slide_fix._PersonaScorer, "score", _silent)
        answer = await deck.click()

        assert [d.remaining_codes for d in answer.repaired] == [[]]

    async def test_a_slide_without_a_new_score_is_still_held(
        self,
        deck: _Deck,
        models: Callable[[int], list[str]],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Scenario: The judge gives no score for the rewrite"""
        models(90)
        await deck.seed("content", signed=True)

        async def _silent(self: carousel_slide_fix._PersonaScorer, text: str) -> None:
            del self, text

        monkeypatch.setattr(carousel_slide_fix._PersonaScorer, "score", _silent)
        answer = await deck.click()

        assert [(d.repaired_codes, d.remaining_codes) for d in answer.repaired] == [
            ([], [_VOICE])
        ]

    async def test_new_notes_replace_the_old_ones(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: The rewrite follows what the judge asked to change"""
        models(90)
        await deck.seed("content", signed=True)

        await deck.click()

        scores = (await deck.state())["persona_scores"]
        assert isinstance(scores, dict)
        assert scores["slide_3"]["suggestions"] == [_SECOND_NOTE]

    async def test_what_still_fails_is_reported(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: A slide the fix could not save"""
        models(40)
        await deck.seed("content", signed=True)
        before = await deck.body()

        answer = await deck.click()

        assert answer.status == REPAIR_STATUS_NOOP
        assert [(d.repaired, d.remaining_codes) for d in answer.repaired] == [
            (False, [_VOICE])
        ]
        assert await deck.body() == before

    async def test_a_higher_score_is_kept_for_the_next_fix(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: A rewrite scores higher and is still under the floor"""
        models(67)
        await deck.seed("content", signed=True)

        answer = await deck.click()

        assert answer.status == REPAIR_STATUS_REPAIRED
        assert [
            (d.repaired, d.rewritten, d.remaining_codes) for d in answer.repaired
        ] == [(False, True, [_VOICE])]
        assert await deck.body() == _REWRITTEN
        assert await deck.score() == 67

    async def test_an_unscored_rewrite_does_not_replace_a_scored_one(
        self,
        deck: _Deck,
        models: Callable[[int], list[str]],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Scenario: The judge scores one rewrite and not the next"""
        models(67)
        await deck.seed("content", signed=True)
        texts = iter([_REWRITTEN, "Outro texto que ninguém avaliou ainda."])
        scores = iter([67.0, None])

        async def _next(self: carousel_slide_fix._ModelRewriter, prompt: str) -> str:
            del self, prompt
            return json.dumps({"pt": {"body": next(texts)}})

        async def _score(
            self: carousel_slide_fix._PersonaScorer, text: str
        ) -> float | None:
            del self, text
            return next(scores)

        monkeypatch.setattr(carousel_slide_fix._ModelRewriter, "rewrite", _next)
        monkeypatch.setattr(carousel_slide_fix._PersonaScorer, "score", _score)
        answer = await deck.click()

        assert await deck.body() == _REWRITTEN
        assert await deck.score() == 67
        assert [d.remaining_codes for d in answer.repaired] == [[_VOICE]]
        entries = (await deck.state())["persona_scores"]
        slides = (await deck.state())["localized_slides"]
        assert isinstance(entries, dict)
        assert isinstance(slides, list)
        judged = text_fingerprint(voice_text(slides[2]))
        assert entries["slide_3"][VOICE_TEXT_FINGERPRINT_KEY] == judged
        assert "rescore_pending" not in entries["slide_3"]

    async def test_a_persons_text_is_not_rewritten_for_its_voice(
        self,
        deck: _Deck,
        models: Callable[[int], list[str]],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Scenario: The fix button corrects the English of a person's text"""
        models(55)
        await deck.seed("content", signed=True)
        await deck.ban(_BANNED, allowed=_BANNED)
        slides = copy.deepcopy((await deck.state())["localized_slides"])
        assert isinstance(slides, list)
        slides[2]["presentation_en"]["body"] = f"The contract says it all {_BANNED}."
        mark = {PERSON_TEXT_KEY: person_mark(voice_text(slides[2]))}
        await deck.engine.update_workflow_state(
            deck.project_id,
            {
                "localized_slides": slides,
                "persona_scores": {"slide_3": {"overall": 55.0, **mark}},
            },
        )
        written = await deck.body()
        asked: list[str] = []

        async def _next(self: carousel_slide_fix._ModelRewriter, prompt: str) -> str:
            del self
            asked.append(prompt)
            if len(asked) == 1:
                return json.dumps({"en": {"body": "The contract says who gets it."}})
            return json.dumps({"pt": {"body": _REWRITTEN}})

        monkeypatch.setattr(carousel_slide_fix._ModelRewriter, "rewrite", _next)
        answer = await deck.click()

        assert len(asked) == 1
        assert _VOICE not in asked[0]
        assert await deck.body() == written
        assert [d.remaining_codes for d in answer.repaired] == [[]]
        assert written_by_person(await deck.state()) == {"slide_3"}

    async def test_each_attempt_reads_the_last_notes(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: The rewrite follows what the judge asked to change"""
        asked = models(60)
        await deck.seed("content", signed=True)

        await deck.click()

        notes = [
            [note for note in (_FIRST_NOTE, _SECOND_NOTE) if note in prompt]
            for prompt in asked
        ]
        assert notes == [[_FIRST_NOTE], [_SECOND_NOTE]]

    async def test_a_concurrent_change_wins(
        self,
        deck: _Deck,
        models: Callable[[int], list[str]],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Scenario: The carousel changed while the models worked"""
        models(90)
        await deck.seed("content", signed=True)
        await deck.engine.update_workflow_state(
            deck.project_id,
            {"content_artifacts_parked": True, "phase_status": "approved"},
        )
        before = await deck.body()
        rewrite = carousel_slide_fix._ModelRewriter.rewrite

        async def _meanwhile(
            self: carousel_slide_fix._ModelRewriter, prompt: str
        ) -> str:
            (await deck.project()).lock_version = LOCK_VERSION + 5
            await deck.db.commit()
            return await rewrite(self, prompt)

        monkeypatch.setattr(carousel_slide_fix._ModelRewriter, "rewrite", _meanwhile)
        with pytest.raises(CarouselConflictError) as raised:
            await deck.click()
        assert raised.value.conflict.code == CONFLICT_CODE_VERSION_CONFLICT
        assert await deck.body() == before
        assert (await deck.state())["phase_status"] == "approved"

    async def test_slow_models_leave_the_slide_as_it_was(
        self,
        deck: _Deck,
        models: Callable[[int], list[str]],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Scenario: The models take too long"""
        models(90)
        await deck.seed("content", signed=True)
        before = await deck.body()

        async def _slow(self: carousel_slide_fix._ModelRewriter, prompt: str) -> str:
            del self, prompt
            await asyncio.sleep(30)
            return ""

        monkeypatch.setattr(company, "COMPANY_FIX_SECONDS", 0.05)
        monkeypatch.setattr(carousel_slide_fix._ModelRewriter, "rewrite", _slow)
        answer = await deck.click()

        assert answer.status == REPAIR_STATUS_NOOP
        assert [d.remaining_codes for d in answer.repaired] == [[_VOICE]]
        assert await deck.body() == before

    async def test_a_slide_fixed_in_time_is_kept(
        self,
        deck: _Deck,
        models: Callable[[int], list[str]],
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Scenario: The models take too long"""
        models(90)
        await deck.seed("content", signed=True)
        await deck.engine.update_workflow_state(
            deck.project_id,
            {
                "persona_scores": {
                    "slide_3": {"overall": 55.0},
                    "slide_4": {"overall": 55.0},
                }
            },
        )
        rewrite = carousel_slide_fix._ModelRewriter.rewrite

        async def _slow_on_4(
            self: carousel_slide_fix._ModelRewriter, prompt: str
        ) -> str:
            if "Slide 4" in prompt:
                await asyncio.sleep(30)
            return await rewrite(self, prompt)

        monkeypatch.setattr(company, "COMPANY_FIX_SECONDS", 1.0)
        monkeypatch.setattr(carousel_slide_fix._ModelRewriter, "rewrite", _slow_on_4)
        monkeypatch.setenv("CONTENT_DRAFT_CONCURRENCY", "2")
        get_settings.cache_clear()
        answer = await deck.click()

        assert answer.status == REPAIR_STATUS_REPAIRED
        assert [(d.slide_index, d.repaired) for d in answer.repaired] == [
            (3, True),
            (4, False),
        ]
        assert await deck.body() == _REWRITTEN

    async def test_other_steps_ask_no_model(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: A company's carousel past the content step"""
        asked = models(90)
        await deck.seed("design", signed=True)

        assert (await deck.click()).status == REPAIR_STATUS_NOOP
        assert not asked


async def test_a_personal_carousel_asks_no_model(
    deck: _Deck, models: Callable[[int], list[str]]
) -> None:
    """Scenario: A personal carousel is repaired as before"""
    asked = models(90)
    await deck.seed("content", signed=False)

    assert (await deck.click()).status == REPAIR_STATUS_NOOP
    assert not asked
