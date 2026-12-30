"""The fix button on a company's carousel held by its voice score.

Gherkin: tests/features/beta_rehearsal_ae0659.feature and, for the queue,
tests/features/company_fix_in_queue_ae0703.feature.
"""

from __future__ import annotations

import asyncio
import copy
import json
from collections.abc import Callable, Iterator
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from rag_backend.api.routes.carousels.deps import CarouselRepairRouteDeps
from rag_backend.api.routes.carousels.repair import repair_carousel
from rag_backend.api.schemas.carousel_repair import CarouselRepairResponse
from rag_backend.application.services.carousel import (
    carousel_repair_service,
    company_slide_repair,
)
from rag_backend.application.services.carousel.carousel_repair_service import (
    CarouselRepairDeps,
    CarouselRepairService,
)
from rag_backend.application.services.carousel.claims_approval import (
    written_by_person,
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
from rag_backend.application.services.carousel.resume_phase import (
    BackgroundResumeParams,
    run_phase,
)
from rag_backend.domain.constants.carousel_autofix import (
    AUTOFIX_STATUS_CONFLICT,
    AUTOFIX_STATUS_FIXED,
    AUTOFIX_STATUS_NOTHING_TO_FIX,
)
from rag_backend.domain.constants.carousel_conflicts import (
    CONFLICT_CODE_RUN_IN_PROGRESS,
)
from rag_backend.domain.constants.carousel_repair import (
    REPAIR_STATUS_NOOP,
    REPAIR_STATUS_QUEUED,
)
from rag_backend.domain.constants.carousel_workflow import (
    PHASE_STATUS_AWAITING_HUMAN,
    PHASE_STATUS_IN_PROGRESS,
    RUN_ACTION_COMPANY_FIX,
)
from rag_backend.domain.constants.persona import PERSON_TEXT_KEY
from rag_backend.domain.models.carousel import CarouselStatus
from rag_backend.domain.models.carousel_conflict import CarouselConflictError
from rag_backend.domain.models.carousel_run import StaleRunEpochError
from rag_backend.domain.models.persona import PersonaProfile
from rag_backend.infrastructure.config.settings import get_settings
from rag_backend.infrastructure.database.carousel_repository import (
    PostgresCarouselRepository,
)
from rag_backend.infrastructure.database.models.carousel import CarouselProjectModel
from rag_backend.infrastructure.external import chat_model_factory
from rag_backend.modules.business_profile import deployed_profile
from rag_backend.modules.business_profile.domain.snapshot import freeze
from rag_backend.modules.editorial import EditorialWorkflowHandlers
from rag_backend.modules.editorial.infrastructure import carousel_slide_fix
from rag_backend.modules.editorial.infrastructure import company_slide_fix as company
from rag_backend.modules.editorial.infrastructure.legacy_carousel_acl import (
    LegacyCarouselAcl,
)
from rag_backend.modules.editorial.infrastructure.pov_inputs import PovInputsAcl
from rag_backend.modules.editorial.public import (
    CarouselProjectWriteOwner,
    SlideFixReport,
)
from rag_backend.modules.generation_queue.infrastructure.models import (
    GenerationRunModel,
)
from tests.support.text_review import text_review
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
_REWRITTEN = "O Argon diz quem recebe e em quanto tempo, no item 3 do contrato."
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
                    text_review=text_review(self.db),
                )
            ),
            workflow=self.engine,
            handlers=EditorialWorkflowHandlers(
                LegacyCarouselAcl(self.db, CarouselProjectWriteOwner(self.db))
            ),
        )
        with patch(_ACCESS, AsyncMock(return_value=await self.project())):
            return await repair_carousel(
                UUID(self.project_id), deps, MagicMock(id="editor")
            )

    async def queued(self) -> list[dict[str, object]]:
        """What waits for the generation worker."""
        own = GenerationRunModel.carousel_project_id == self.project_id
        rows = await self.db.scalars(select(GenerationRunModel.payload).where(own))
        return [dict(each) for each in rows]

    async def fix(self) -> SlideFixReport:
        """The request, then the worker's run of what it queued."""
        assert (await self.click()).status == REPAIR_STATUS_QUEUED
        assert (await self.project()).phase_status == PHASE_STATUS_IN_PROGRESS
        (payload,) = await self.queued()
        reports: list[SlideFixReport | None] = []
        run = company_slide_repair.run_company_slide_fix

        async def _kept(
            db: AsyncSession, project_id: str, engine: EditorialWorkflowService
        ) -> SlideFixReport | None:
            reports.append(await run(db, project_id, engine))
            return reports[-1]

        with patch.object(company_slide_repair, "run_company_slide_fix", _kept):
            params = BackgroundResumeParams(**payload)
            await run_phase(self.engine, params, self.db)
        assert (await self.project()).phase_status == PHASE_STATUS_AWAITING_HUMAN
        (report,) = reports
        assert report is not None
        return report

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

        report = await deck.fix()

        assert report.status == AUTOFIX_STATUS_FIXED
        assert [(s.slide_index, s.fixed, s.rules) for s in report.slides] == [
            (3, True, ())
        ]
        assert await deck.body() == _REWRITTEN
        assert await deck.score() == 90
        assert (await deck.project()).lock_version == LOCK_VERSION + 2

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

        await deck.fix()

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

        report = await deck.fix()

        assert [(s.slide_index, s.rules) for s in report.slides] == [(3, ())]
        assert _BANNED in asked[0]
        assert await deck.body() == _REWRITTEN

    async def test_a_rewrite_that_breaks_a_rule_is_not_saved(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: A rewrite breaks a rule of the profile"""
        models(90)
        await deck.seed("content", signed=True)
        await deck.ban("em quanto tempo")
        before = await deck.body()

        report = await deck.fix()

        assert report.status == AUTOFIX_STATUS_NOTHING_TO_FIX
        assert [s.fixed for s in report.slides] == [False]
        assert report.slides[0].rules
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

        report = await deck.fix()

        assert report.status == AUTOFIX_STATUS_NOTHING_TO_FIX
        assert await deck.body() == before
        assert [used in prompt for prompt in asked[:2]] == [False, True]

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
        report = await deck.fix()

        assert [s.rules for s in report.slides] == [()]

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
        report = await deck.fix()

        assert [(s.fixed, s.rules) for s in report.slides] == [(False, (_VOICE,))]
        assert await deck.score() == 55.0

    async def test_new_notes_replace_the_old_ones(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: The rewrite follows what the judge asked to change"""
        models(90)
        await deck.seed("content", signed=True)

        await deck.fix()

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

        report = await deck.fix()

        assert report.status == AUTOFIX_STATUS_NOTHING_TO_FIX
        assert [(s.fixed, s.rules) for s in report.slides] == [(False, (_VOICE,))]
        assert await deck.body() == before

    async def test_a_higher_score_is_kept_for_the_next_fix(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: A rewrite scores higher and is still under the floor"""
        models(67)
        await deck.seed("content", signed=True)

        report = await deck.fix()

        assert report.status == AUTOFIX_STATUS_FIXED
        assert [(s.fixed, s.saved, s.rules) for s in report.slides] == [
            (False, True, (_VOICE,))
        ]
        assert await deck.body() == _REWRITTEN
        assert await deck.score() == 67

    async def test_a_few_points_do_not_replace_the_text(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: A rewrite gains only a few points and is still under the floor"""
        await deck.seed("content", signed=True)
        body, stored = await deck.body(), await deck.score()
        models(int(stored) + 9)

        report = await deck.fix()

        assert report.status == AUTOFIX_STATUS_NOTHING_TO_FIX
        assert [(s.fixed, s.saved, s.rules) for s in report.slides] == [
            (False, False, (_VOICE,))
        ]
        assert (await deck.body(), await deck.score()) == (body, stored)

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
        report = await deck.fix()

        assert await deck.body() == _REWRITTEN
        assert await deck.score() == 67
        assert [s.rules for s in report.slides] == [(_VOICE,)]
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
        report = await deck.fix()

        assert len(asked) == 1
        assert _VOICE not in asked[0]
        assert await deck.body() == written
        assert [s.rules for s in report.slides] == [()]
        assert written_by_person(await deck.state()) == {"slide_3"}

    async def test_each_attempt_reads_the_last_notes(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: The rewrite follows what the judge asked to change"""
        asked = models(60)
        await deck.seed("content", signed=True)

        await deck.fix()

        notes = [
            [note for note in (_FIRST_NOTE, _SECOND_NOTE) if note in prompt]
            for prompt in asked
        ]
        assert notes[:2] == [[_FIRST_NOTE], [_SECOND_NOTE]]
        assert notes[2:] == [[_SECOND_NOTE]] * (len(notes) - 2)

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
        report = await deck.fix()

        assert report.status == AUTOFIX_STATUS_CONFLICT
        assert await deck.body() == before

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
        report = await deck.fix()

        assert report.status == AUTOFIX_STATUS_NOTHING_TO_FIX
        assert [s.rules for s in report.slides] == [(_VOICE,)]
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

        monkeypatch.setattr(company, "COMPANY_FIX_SECONDS", 10.0)
        monkeypatch.setattr(carousel_slide_fix._ModelRewriter, "rewrite", _slow_on_4)
        monkeypatch.setenv("CONTENT_DRAFT_CONCURRENCY", "2")
        get_settings.cache_clear()
        report = await deck.fix()

        assert report.status == AUTOFIX_STATUS_FIXED
        assert [(s.slide_index, s.fixed) for s in report.slides] == [
            (3, True),
            (4, False),
        ]
        assert await deck.body() == _REWRITTEN

    async def test_the_request_only_queues_the_fix(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: The fix waits its turn instead of holding the request"""
        asked = models(90)
        await deck.seed("content", signed=True)

        answer = await deck.click()

        assert answer.status == REPAIR_STATUS_QUEUED
        assert not asked
        (payload,) = await deck.queued()
        assert (payload["action"], payload["reviewer_id"]) == (
            RUN_ACTION_COMPANY_FIX,
            "editor",
        )
        assert (await deck.project()).phase_status == PHASE_STATUS_IN_PROGRESS

    async def test_a_second_click_queues_nothing_more(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: The fix is asked for twice"""
        models(90)
        await deck.seed("content", signed=True)
        await deck.click()

        with pytest.raises(CarouselConflictError) as raised:
            await deck.click()

        assert raised.value.conflict.code == CONFLICT_CODE_RUN_IN_PROGRESS
        assert len(await deck.queued()) == 1

    async def test_a_carousel_without_held_slides_is_not_queued(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: No check holds the company's carousel"""
        asked = models(90)
        await deck.seed("content", signed=True)
        await deck.engine.update_workflow_state(
            deck.project_id, {"persona_scores": {"slide_3": {"overall": 90.0}}}
        )

        assert (await deck.click()).status == REPAIR_STATUS_NOOP
        assert not asked
        assert not await deck.queued()

    async def test_a_broken_fix_gives_the_review_back(
        self, deck: _Deck, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Scenario: The fix itself breaks"""
        await deck.seed("content", signed=True)
        before = await deck.body()
        assert (await deck.click()).status == REPAIR_STATUS_QUEUED
        (payload,) = await deck.queued()
        monkeypatch.setattr(
            company_slide_repair,
            "run_company_slide_fix",
            AsyncMock(side_effect=RuntimeError("no model")),
        )
        undone = AsyncMock()
        monkeypatch.setattr(deck.db, "rollback", undone)

        params = BackgroundResumeParams(**payload)
        state = await run_phase(deck.engine, params, deck.db)

        undone.assert_awaited_once()
        assert state["phase_status"] == PHASE_STATUS_AWAITING_HUMAN
        assert (await deck.project()).phase_status == PHASE_STATUS_AWAITING_HUMAN
        assert await deck.body() == before

    async def test_a_fix_that_lost_the_carousel_touches_nothing(
        self, deck: _Deck, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Scenario: Another run took the carousel over"""
        await deck.seed("content", signed=True)
        await deck.click()
        (payload,) = await deck.queued()
        monkeypatch.setattr(
            company_slide_repair,
            "run_company_slide_fix",
            AsyncMock(side_effect=StaleRunEpochError(deck.project_id)),
        )

        with pytest.raises(StaleRunEpochError):
            await run_phase(deck.engine, BackgroundResumeParams(**payload), deck.db)
        assert (await deck.project()).phase_status == PHASE_STATUS_IN_PROGRESS

    async def test_other_steps_ask_no_model(
        self, deck: _Deck, models: Callable[[int], list[str]]
    ) -> None:
        """Scenario: A company's carousel past the content step"""
        asked = models(90)
        await deck.seed("design", signed=True)

        assert (await deck.click()).status == REPAIR_STATUS_NOOP
        assert not asked


async def test_a_personal_carousel_is_fixed_too(
    deck: _Deck, models: Callable[[int], list[str]]
) -> None:
    """Scenario: The fix button works in the personal studio"""
    asked = models(90)
    await deck.seed("content", signed=False)

    report = await deck.fix()

    assert report.status == AUTOFIX_STATUS_FIXED
    assert asked
    assert await deck.body() == _REWRITTEN
    assert await deck.score() == 90


async def test_a_personal_carousel_that_nothing_holds_asks_no_model(
    deck: _Deck, models: Callable[[int], list[str]]
) -> None:
    """Scenario: No check holds the personal carousel"""
    asked = models(90)
    await deck.seed("content", signed=False)
    await deck.engine.update_workflow_state(
        deck.project_id, {"persona_scores": {"slide_3": {"overall": 85.0}}}
    )

    assert (await deck.click()).status == REPAIR_STATUS_NOOP
    assert not asked
